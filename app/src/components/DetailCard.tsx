/**
 * The tapped venue's card on the map: the flat map card grown to hold its details. Venue name and address, the walk
 * (and the train when it is not slower), then the venue's shows of the night: name, acts, time, price, sold out,
 * link, star (and "attended?" once starred). Its height is capped; the show list scrolls inside it.
 *
 * MapPage draws it into its own element and the map engine places that element beside the venue's dot. Not modal: the
 * map stays usable around it. Escape, the close button, the back gesture and a tap on empty map close it.
 */
import { SaveControls } from './EventSheet';
import { viewOf } from '../logic/events';
import type { AppEvent, Venue } from '../data/load';
import type { TrainOption } from '../routing/train';
import { detectPlatform } from '../logic/calendar';
import { directionsUrl } from '../logic/directions';
import './detailcard.css';

export interface DetailInfo {
  /** walking minutes (null while unknown) */
  walkMin: number | null;
  train: TrainOption | null;
}

/** One venue's part of the card. */
export interface VenueShows {
  venue: Venue;
  events: AppEvent[];
  /** What stands in place of shows, and the next night with one. */
  note: string;
  next: { night: string; text: string } | null;
}

interface Props {
  /** The tapped or searched venue, then any other venue at the same address. */
  venues: VenueShows[];
  info: DetailInfo;
  onNight: (venueId: string, night: string) => void;
  onClose: () => void;
  /** The orb view's card: a link back to the map with this venue's route. */
  onRoute?: () => void;
}

function TrainLine({ train }: { train: TrainOption }) {
  const legs = train.legs?.length ? train.legs : [train];
  return (
    <span class="dcard-train">
      or{' '}
      {legs.map((l, k) => (
        <>
          {k > 0 && (
            <span class="dcard-transfer" aria-label="change to">
              →
            </span>
          )}
          <span key={k} class="bullet" style={{ background: l.muted ?? l.colour ?? '#9F9D9E', color: /^[NQRW]$/.test(l.ref) ? '#1C1824' : undefined }}>
            {l.ref}
          </span>
        </>
      ))}{' '}
      {Math.max(1, Math.round(train.minutes))} min
    </span>
  );
}

const Out = () => (
  <svg width="11" height="11" viewBox="0 0 12 12" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.4">
    <path d="M4.5 2.5h5v5M9.5 2.5L3 9" stroke-linecap="round" />
  </svg>
);

export function DetailCard({ venues, info, onNight, onClose, onRoute }: Props) {
  const { venue } = venues[0];
  const walk = info.walkMin != null ? `${Math.max(1, Math.round(info.walkMin))} min walk` : null;
  return (
    <section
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
          {venue.address && (
            <p class="dcard-addr">
              {venue.address}{' '}
              <a class="dcard-dir" href={directionsUrl(venue, detectPlatform(navigator.userAgent, navigator.maxTouchPoints))} target="_blank" rel="noopener noreferrer">
                directions
                <span class="sr-only"> to {venue.name} (opens your maps app)</span>
                <Out />
              </a>
            </p>
          )}
          {(walk || info.train) && (
            <p class="dcard-way">
              {walk && <span>{walk}</span>}
              {info.train && <TrainLine train={info.train} />}
            </p>
          )}
          {onRoute && (
            <button type="button" class="dcard-next dcard-route" onClick={onRoute}>
              show route on map ›
            </button>
          )}
        </div>
        <button class="icon-btn dcard-close" aria-label="Close" onClick={onClose}>
          <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
            <path d="M4 4l10 10M14 4L4 14" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
          </svg>
        </button>
      </header>
      <div class="dcard-list">
        {venues.map((x, k) => (
          <section key={x.venue.id} class="dcard-venue">
            {k > 0 && <h2 class="dcard-name dcard-also">{x.venue.name}</h2>}
            <ol aria-label={`Shows at ${x.venue.name}`}>
              {x.events.map((e) => {
                const ev = viewOf(e, x.venue);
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
                            <Out />
                          </a>
                        )}
                      </p>
                    </article>
                    <SaveControls event={ev} compact />
                  </li>
                );
              })}
              {!x.events.length && (
                <li class="dcard-none">
                  <span class="faint">{x.note}</span>
                  {x.next && (
                    <button type="button" class="dcard-next" onClick={() => onNight(x.venue.id, x.next!.night)}>
                      next: {x.next.text} ›
                    </button>
                  )}
                </li>
              )}
            </ol>
          </section>
        ))}
      </div>
    </section>
  );
}
