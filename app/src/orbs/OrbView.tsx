/**
 * The orb view (Waverly, 2026-12-29): the night's venues as glowing orbs in dark space around the map's origin, opened
 * over the map page. Placement: logic/orbs.ts. Drawing and gestures: scene.ts. Loaded only when opened.
 *
 * A tap on an orb opens the map's detail card beside it; tapping elsewhere or moving the view closes it, and the orb
 * keeps a third colour for the session.
 */
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'preact/hooks';
import { DetailCard, type DetailInfo, type VenueShows } from '../components/DetailCard';
import type { Venue } from '../data/load';
import { placeOrbs } from '../logic/orbs';
import { meters, type LonLat } from '../logic/geo';
import type { Origin } from '../state/session';
import { OrbScene } from './scene';
import './orbs.css';

interface Props {
  visible: boolean;
  origin: Origin;
  /** Every venue of the night, also those whose shows have all started: spots don't shift as the night goes on. */
  allVenues: Venue[];
  /** Venues with a show still to come: the orbs. */
  venues: Venue[];
  /** The night's date, and its name on screen ('tonight', 'Sat Dec 12'). */
  night: string;
  nightLabel: string;
  touched: string[];
  onTouched: (id: string) => void;
  showsAt: (v: Venue) => VenueShows;
  routeTo: (v: Venue) => Promise<DetailInfo | null>;
  onRoute: (id: string) => void;
  onClose: () => void;
}

const ROUTE_WAIT_MS = 350;

export default function OrbView(p: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const card = useRef<HTMLDivElement>(null);
  const root = useRef<HTMLDivElement>(null);
  const scene = useRef<OrbScene | null>(null);
  const [open, setOpen] = useState<{ id: string; info: DetailInfo | null; keyboard: boolean } | null>(null);
  const [failed, setFailed] = useState(false);
  const openId = open?.id ?? null;
  const at: LonLat = [p.origin.lon, p.origin.lat];
  const key = `${p.night}|${at.join()}|${p.allVenues.length}|${p.venues.map((v) => v.id).join()}`;
  const spots = useMemo(() => {
    const live = new Set(p.venues.map((v) => v.id));
    return placeOrbs(at, p.allVenues, p.night).filter((s) => live.has(s.id));
  }, [key]);
  const byId = useMemo(() => new Map(p.venues.map((v) => [v.id, v])), [key]);

  // the scene's callbacks always see the newest props and state
  const live = useRef({ select, close });
  live.current = { select, close };

  function select(id: string | null, keyboard = false) {
    const v = id ? byId.get(id) : undefined;
    if (!v) return close();
    if (id === openId) return;
    if (openId) p.onTouched(openId);
    if (keyboard) scene.current?.face(v.id);
    setOpen({ id: v.id, info: null, keyboard });
    const show = (info: DetailInfo) => setOpen((o) => (o?.id === v.id ? { ...o, info } : o));
    const estimate = { walkMin: (meters(at, [v.lon, v.lat]) * 1.25) / 80, train: null };
    const wait = setTimeout(() => show(estimate), ROUTE_WAIT_MS);
    void p.routeTo(v).catch(() => null).then((r) => { clearTimeout(wait); show(r ?? estimate); });
  }

  function close() {
    if (!openId) return;
    p.onTouched(openId);
    setOpen(null);
  }

  useEffect(() => {
    let s: OrbScene;
    try {
      s = new OrbScene(canvas.current!, { onTap: (id) => live.current.select(id), onMove: () => live.current.close() }, matchMedia('(prefers-reduced-motion: reduce)').matches);
    } catch {
      setFailed(true); // no WebGL
      return;
    }
    scene.current = s;
    const el = root.current!;
    const fit = () => { s.resize(el.clientWidth, el.clientHeight); };
    s.setOrbs(spots);
    fit();
    s.reset({ intro: true });
    const ro = new ResizeObserver(() => { live.current.close(); fit(); });
    ro.observe(el);
    if (new URLSearchParams(location.search).get('debug') === '1') (window as unknown as { __orbs?: OrbScene }).__orbs = s;
    canvas.current!.focus({ preventScroll: true });
    return () => { ro.disconnect(); s.dispose(); scene.current = null; };
  }, []);

  useEffect(() => { scene.current?.setOrbs(spots); }, [spots]);
  useEffect(() => { if (openId && !byId.has(openId)) setOpen(null); }, [byId]);
  useEffect(() => { scene.current?.setState(new Set(p.touched), openId); }, [p.touched, openId]);
  useEffect(() => {
    const run = () => scene.current?.setRunning(p.visible && !document.hidden);
    run();
    document.addEventListener('visibilitychange', run);
    return () => document.removeEventListener('visibilitychange', run);
  }, [p.visible]);

  // the card sits beside its orb, inside the screen
  useLayoutEffect(() => {
    const el = card.current;
    if (!el || !open?.info) return;
    const o = scene.current?.project(open.id);
    const W = root.current!.clientWidth, H = root.current!.clientHeight;
    const w = el.offsetWidth, h = el.offsetHeight;
    const x = o ? o.x : W / 2, y = o ? o.y : H / 2, gap = (o ? o.r * 1.8 : 0) + 12;
    const TOP = 42, SIDE = 12, BOTTOM = 14;
    const cx = (l: number) => Math.max(SIDE, Math.min(W - SIDE - w, l));
    const cy = (t: number) => Math.max(TOP, Math.min(H - BOTTOM - h, t));
    // the first spot that covers neither its orb, the main orb nor the buttons; else the one that covers least
    const main = scene.current?.project('');
    const box = (q: { x: number; y: number; r: number }, k: number) => [q.x - q.r * k, q.y - q.r * k, q.x + q.r * k, q.y + q.r * k];
    const keep = [[W - 70, H - 126, W, H, 1], ...(o ? [[...box(o, 1.8), 4]] : []), ...(main ? [[...box(main, 1.9), 2]] : [])];
    const spots = [
      [cx(x - w / 2), cy(y + gap)], [cx(x - w / 2), cy(y - gap - h)],
      [cx(x), cy(y + gap)], [cx(x - w), cy(y + gap)], [cx(x), cy(y - gap - h)], [cx(x - w), cy(y - gap - h)],
      [cx(x + gap), cy(y - h / 2)], [cx(x - gap - w), cy(y - h / 2)],
      // a tall card on a small phone: along the bottom or the top
      [cx(x - w / 2), cy(H)], [SIDE, cy(H)], [cx(x - w / 2), TOP], [SIDE, TOP],
    ];
    const covers = ([l, t]: number[]) => keep.reduce((n, [x0, y0, x1, y1, k]) => n + k * Math.max(0, Math.min(l + w, x1) - Math.max(l, x0)) * Math.max(0, Math.min(t + h, y1) - Math.max(t, y0)), 0);
    const [left, top] = spots.reduce((best, q) => (covers(q) < covers(best) - 1 ? q : best));
    el.style.transform = `translate(${Math.round(left)}px, ${Math.round(top)}px)`;
    if (open.keyboard) el.querySelector<HTMLElement>('.dcard')?.focus({ preventScroll: true });
  }, [open]);

  const n = p.venues.length;
  const place = p.origin.kind === 'search' ? `around ${(p.origin.label ?? 'your search').split(',')[0]}` : p.origin.kind === 'user' ? 'around you' : 'around a corner of the city';
  const v = open?.info ? byId.get(open.id) : undefined;

  return (
    <div
      ref={root}
      class="orb-view"
      role="region"
      aria-label={`Shows ${p.nightLabel} in space, ${place}`}
      onKeyDown={(e) => { if (e.key === 'Escape') { e.preventDefault(); openId ? close() : p.onClose(); } }}
    >
      <canvas ref={canvas} class="orb-canvas" tabIndex={0} role="img" aria-label="Orbs for each venue. Arrow keys look around, shift and arrow keys travel, plus and minus zoom." />
      <p class="orb-caption" aria-live="polite">
        {failed ? "This view can't be shown on this device" : n ? <><span>{p.nightLabel}</span> <span class="dim">{n} {n === 1 ? 'venue' : 'venues'} {place}</span></> : `no more shows ${p.nightLabel}`}
      </p>
      <ul class="orb-list" aria-label="Venues, nearest first">
        {spots.map((s) => (
          <li key={s.id}><button type="button" onClick={() => select(s.id, true)}>{byId.get(s.id)?.name}</button></li>
        ))}
      </ul>
      {v && (
        <div ref={card} class="dcard-host orb-card">
          <DetailCard key={v.id} venues={[p.showsAt(v)]} info={open!.info!} onNight={() => {}} onRoute={() => { p.onTouched(v.id); p.onRoute(v.id); }} onClose={close} />
        </div>
      )}
      <div class="orb-buttons">
        <button type="button" class="icon-btn card" aria-label="Back to the map" onClick={p.onClose}>
          <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round">
            <path d="M3.5 6.5l5.5-2 6 2 5.5-2v13l-5.5 2-6-2-5.5 2zM9 4.5v13M15 6.5v13" />
          </svg>
        </button>
        <button type="button" class="icon-btn card" aria-label="Reset view" onClick={() => { close(); scene.current?.reset(); }}>
          <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6">
            <circle cx="12" cy="12" r="3" fill="currentColor" stroke="none" />
            <path d="M12 3v3M12 18v3M3 12h3M18 12h3" stroke-linecap="round" />
            <circle cx="12" cy="12" r="7" />
          </svg>
        </button>
      </div>
    </div>
  );
}
