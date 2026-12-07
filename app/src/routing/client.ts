// Promise client for the routing worker (app/src/routing/worker.ts).
//   const routing = createRoutingClient();            // data under <BASE_URL>data/
//   const r = await routing.route({ from: [lon, lat], to: [lon, lat] });   // r.minutes, r.streets, r.train
//   const many = await routing.routeMany([lon, lat], targets, { maxMeters: 3000 });
import type { LonLat } from './graph';
import type { ManyOptions, Route } from './astar';
import type { RouteRequest, RouteResult } from './worker';

interface Pending { resolve: (v: unknown) => void; reject: (e: Error) => void }

export class RoutingClient {
  private seq = 0;
  private pending = new Map<number, Pending>();
  private ready: Promise<unknown>;

  constructor(private worker: Worker, base: string) {
    worker.onmessage = (e: MessageEvent) => {
      const { id, ok, result, error } = e.data ?? {};
      const p = this.pending.get(id);
      if (!p) return;
      this.pending.delete(id);
      if (ok) p.resolve(result); else p.reject(new Error(error));
    };
    this.ready = this.call('init', { base });
  }

  private call<T>(type: string, args: unknown): Promise<T> {
    const id = ++this.seq;
    return new Promise<T>((resolve, reject) => {
      this.pending.set(id, { resolve: resolve as (v: unknown) => void, reject });
      this.worker.postMessage({ id, type, args });
    });
  }

  /** Resolves when the graph and subway data are loaded (rejects if they cannot be). */
  whenReady(): Promise<unknown> { return this.ready; }

  async route(req: RouteRequest): Promise<RouteResult | null> {
    await this.ready;
    return this.call('route', req);
  }

  async routeMany(from: LonLat, targets: LonLat[], opts: ManyOptions = {}): Promise<(Route | null)[]> {
    await this.ready;
    return this.call('routeMany', { ...opts, from, targets });
  }

  async nearest(point: LonLat): Promise<LonLat | null> {
    await this.ready;
    return this.call('nearest', { point });
  }

  terminate() { this.worker.terminate(); }
}

/** Starts the worker (Vite module worker) and points it at `<base>`, default `<BASE_URL>data/`. */
export function createRoutingClient(base?: string): RoutingClient {
  const env = (import.meta as unknown as { env?: { BASE_URL?: string } }).env;
  const b = base ?? new URL((env?.BASE_URL ?? '/') + 'data/', location.href).href;
  const worker = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' });
  return new RoutingClient(worker, b);
}
