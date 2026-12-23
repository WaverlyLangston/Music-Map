// Routing web worker. Messages: { id, type: 'init' | 'route' | 'routeMany', args } -> { id, ok, result | error }.
//   init      { base }                      base URL of the data folder (…/data/); loads graph + subway once
//   route     { from, to, train? }          -> Route & { train: TrainOption | null }   (train defaults to true)
//   routeMany { from, targets, maxMeters?, geometry? } -> (Route | null)[]
// See docs/app/data-contract.md.
import { WalkGraph, type LonLat, type WalkMeta } from './graph';
import { route, routeMany, type ManyOptions, type Route } from './astar';
import { planTrain, type SubwayData, type TrainOption } from './train';
import { crossStubs } from './stubs';
import { venueStreet, type VenueStreet } from './venueStreet';

export interface RouteRequest { from: LonLat; to: LonLat; train?: boolean; /** also return cross-street stubs */ stubs?: boolean; /** the venue's address: also return its street for the label */ address?: string | null }
export interface RouteResult extends Route { train: TrainOption | null; stubs?: LonLat[][]; venueStreet?: VenueStreet | null }
export interface ManyRequest extends ManyOptions { from: LonLat; targets: LonLat[] }

export class Router {
  constructor(readonly graph: WalkGraph, readonly subway: SubwayData | null) {}

  route(req: RouteRequest): RouteResult | null {
    const r = route(this.graph, req.from, req.to);
    if (!r) return null;
    let train: TrainOption | null = null;
    if (req.train !== false && this.subway) {
      train = planTrain(this.subway, req.from, req.to, r.minutes,
        (o, pts) => routeMany(this.graph, o, pts, { geometry: false, maxMeters: 2500 }).map((x) => x?.meters ?? null),
        { always: true }); // the page decides when a slower trip is shown (train.slower)
    }
    const out: RouteResult = { ...r, train };
    if (req.stubs) out.stubs = crossStubs(this.graph, r.coords);
    if (req.address) out.venueStreet = venueStreet(this.graph, req.to, req.address);
    return out;
  }

  /** Nearest point on the street graph (null when nothing within ~1.5 km). */
  nearest(p: LonLat): LonLat | null {
    return this.graph.snap(p[0], p[1])?.point ?? null;
  }

  routeMany(req: ManyRequest): (Route | null)[] {
    return routeMany(this.graph, req.from, req.targets, req);
  }
}

export async function loadRouter(base: string, fetchFn: typeof fetch = fetch): Promise<Router> {
  const b = base.endsWith('/') ? base : base + '/';
  const [meta, bin, subway] = await Promise.all([
    fetchFn(b + 'graph/walk.json').then((r) => { if (!r.ok) throw new Error('walk.json ' + r.status); return r.json() as Promise<WalkMeta>; }),
    fetchFn(b + 'graph/walk.bin').then((r) => { if (!r.ok) throw new Error('walk.bin ' + r.status); return r.arrayBuffer(); }),
    fetchFn(b + 'transit/subway.json').then((r) => (r.ok ? (r.json() as Promise<SubwayData>) : null)).catch(() => null),
  ]);
  return new Router(WalkGraph.decode(meta, bin), subway);
}

// ---- worker wiring (only when running inside a worker) ----
interface WorkerScope {
  postMessage(m: unknown): void;
  onmessage: ((e: MessageEvent) => void) | null;
}
declare const WorkerGlobalScope: unknown;
const isWorker = typeof self !== 'undefined' && typeof WorkerGlobalScope !== 'undefined';

if (isWorker) {
  const scope = self as unknown as WorkerScope;
  let router: Promise<Router> | null = null;
  scope.onmessage = async (e: MessageEvent) => {
    const { id, type, args } = e.data ?? {};
    try {
      if (type === 'init') {
        router = loadRouter(args.base);
        await router;
        scope.postMessage({ id, ok: true, result: null });
        return;
      }
      if (!router) throw new Error('routing worker not initialised');
      const r = await router;
      const result = type === 'route' ? r.route(args) : type === 'routeMany' ? r.routeMany(args)
        : type === 'nearest' ? r.nearest(args.point) : undefined;
      if (result === undefined) throw new Error('unknown message ' + type);
      scope.postMessage({ id, ok: true, result });
    } catch (err) {
      scope.postMessage({ id, ok: false, error: String((err as Error)?.message ?? err) });
    }
  };
}
