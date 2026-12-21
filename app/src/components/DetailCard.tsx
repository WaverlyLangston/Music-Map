/**
 * The docked detail card (`?details=card`, src/state/details.ts): the map's flat card for a tapped venue, expanded
 * and centred at the bottom of the map, as the only place for its details (no dot sheet). Venue name and address,
 * the walk (and the train when it is not slower), then the venue's shows of the night: name, acts, time, price,
 * sold out, link, star (and "attended?" once starred). Its height is capped; the show list scrolls inside it.
 *
 * Not modal: the map stays usable above it. Escape, the close button, the back gesture and a tap on empty map close
 * it (the page wires `onClose` to the same history layer the dot sheet uses).
 */
import { useEffect, useRef } from 'preact/hooks';
import type { RefObject } from 'preact';
import { SaveControls } from './EventSheet';
import { viewOf } from '../logic/events';
import type { AppEvent, Venue } from '../data/load';
import type { TrainOption } from '../routing/train';
import './detailcard.css';

export interface DetailInfo {
  /** walking minutes (null while unknown) */
  walkMin: number | null;
  /** the searched venue itself */
  here?: boolean;
  train: TrainOption | null;
}

interface Props {
  open: boolean;
  venue: Venue | null;
  events: AppEvent[];
  info: DetailInfo | null;
  emptyNote?: string;
  onClose: () => void;
  /** set to the card element, so the page can frame the route above it */
  cardRef?: RefObject<HTMLElement>;
  /** called after the card is drawn or changes height (px) */
  onHeight?: (h: number) => void;
}

function TrainLine({ train }: { train: TrainOption }) {
  const legs = train.legs?.length ? train.legs : [train];
  return (
    <span class="dcard-train">
      or{' '}
      {legs.map((l, k) => (
        <span key={k} class="bullet" style={{ background: l.muted ?? l.colour ?? '#9F9D9E', color: /^[NQRW]$/.test(l.ref) ? '#1C1824' : undefined }}>
          {l.ref}
        </span>
      ))}{' '}
      {Math.max(1, Math.round(train.minutes))} min
    </span>
  );
}

export function DetailCard({ open, venue, events, info, emptyNote, onClose, cardRef, onHeight }: Props) {
  const own = useRef<HTMLElement>(null);
  const ref = cardRef ?? own;
  const lastH = useRef(0);

  // focus the card when it opens for a venue (keyboard and screen reader users land on it), without scrolling
  useEffect(() => {
    if (open && venue) ref.current?.focus({ preventScroll: true });
  }, [open, venue?.id]);

  // report height changes (the page reframes the route so it stays clear of the card)
  useEffect(() => {
    const el = ref.current;
    if (!open || !el || typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(() => {
      const h = Math.round(el.getBoundingClientRect().height);
      if (Math.abs(h - lastH.current) > 8) { lastH.current = h; onHeight?.(h); }
    });
    ro.observe(el);
    return () => { ro.disconnect(); lastH.current = 0; };
  }, [open, !!venue]);

  if (!open || !venue) return null;
  const walk = info?.here ? 'you are here' : info?.walkMin != null ? `${Math.max(1, Math.round(info.walkMin))} min walk` : null;
  return (
    <section
      ref={ref as RefObject<HTMLElement>}
      class="dcard"
      role="dialog"
      aria-modal="false"
      aria-label={venue.name}
      tabIndex={-1}
      onKeyDown={(e) => {
        if (e.key === 'Escape') { e.stopPropagation(); e.preventDefault(); onClose(); }
      }}
    >
      <header class="dcard-head">
        <div class="dcard-headtext">
          <h2 class="dcard-name">{venue.name}</h2>
          {venue.address && <p class="dcard-addr">{venue.address}</p>}
          {(walk || (info?.train && !info.here)) && (
            <p class="dcard-way">
              {walk && <span>{walk}</span>}
              {info?.train && !info.here && <TrainLine train={info.train} />}
            </p>
          )}
        </div>
        <button class="icon-btn dcard-close" aria-label="Close" onClick={onClose}>
          <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
            <path d="M4 4l10 10M14 4L4 14" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
          </svg>
        </button>
      </header>
      <ol class="dcard-list" aria-label={`Shows at ${venue.name}`}>
        {events.map((e) => {
          const ev = viewOf(e, venue);
          const sh = ev.show;
          return (
            <li key={e.id} class="dcard-ev">
              <article class="dcard-ev-main" aria-label={sh.label}>
                {sh.name && <h3 class="dcard-title">{sh.name}</h3>}
                {sh.performers && <p class={sh.name ? 'dcard-perf' : 'dcard-perf is-lead'}>{sh.performers}</p>}
                <p class="dcard-meta">
                  <span>{sh.time}</span>
                  {sh.price && <span class="dim">{sh.price}</span>}
                  {e.soldOut && <span class="tag sold-out">sold out</span>}
                  {sh.link && (
                    <a class="dcard-link" href={sh.link.href} target="_blank" rel="noopener noreferrer">
                      {sh.link.label}
                      <span class="sr-only"> for {sh.label} (opens in a new tab)</span>
                      <svg width="11" height="11" viewBox="0 0 12 12" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.4">
                        <path d="M4.5 2.5h5v5M9.5 2.5L3 9" stroke-linecap="round" />
                      </svg>
                    </a>
                  )}
                </p>
              </article>
              <SaveControls event={ev} compact />
            </li>
          );
        })}
        {!events.length && <li class="faint dcard-none">{emptyNote ?? 'No more shows here today.'}</li>}
      </ol>
      {/* on a phone the card covers the map's own attribution line, so the card carries it (detailcard.css) */}
      <p class="dcard-attrib faint">© OpenStreetMap</p>
    </section>
  );
}
