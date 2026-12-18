/**
 * Event display shared by the map's dot sheet, search and profile.
 *
 * - `EventBlock`: one event as the spec's dot sheet lists it, from the event's `show` strings (made by the export):
 *   event name line (none when blank), performers line, date and time, price, sold-out tag, link, star, and once
 *   starred an "attended?" checkbox that is enabled from the event's start.
 * - `EventSheet`: a bottom sheet with one event (venue header) plus "show on map".
 * - `VenueSheet`: the map's dot sheet — venue name, address in small type, then the given events in order.
 */
import type { ComponentChildren } from 'preact';
import { Sheet } from './Sheet';
import { Star } from './Star';
import { offerCalendar } from './AddToCalendar';
import { saves, toggleStar, markAttended, canSetAttended } from '../state/saves';
import { requestMapFocus } from '../state/mapFocus';
import { viewOf, snapshotOf, type EventView } from '../logic/events';
import type { AppEvent, Venue } from '../data/load';
import './event.css';

/** Star + "attended?" for one event (used by EventBlock; reads the live saves store). */
export function SaveControls({ event, compact = false }: { event: EventView; compact?: boolean }) {
  const row = saves.value[event.id];
  const starred = !!row?.starred_at;
  const label = event.show.label;
  const started = canSetAttended(event);
  const hintId = `att-hint-${event.id}`;
  return (
    <div class={`save-controls${compact ? ' compact' : ''}`}>
      <Star on={starred} label={label} onToggle={(on) => {
          toggleStar(event.id, row?.snapshot ?? snapshotOf(event), on);
          if (on) offerCalendar(event);
        }} />
      {(starred || row?.attended != null) && (
        <label class={`attended${started ? '' : ' is-disabled'}`}>
          <input
            type="checkbox"
            checked={row?.attended === true}
            disabled={!started}
            aria-describedby={started ? undefined : hintId}
            onChange={(e) => markAttended(event.id, (e.currentTarget as HTMLInputElement).checked ? true : false)}
          />
          <span>attended?</span>
          {!started && (
            <span id={hintId} class="sr-only">
              Available once the show starts
            </span>
          )}
        </label>
      )}
    </div>
  );
}

export function EventBlock({ event, headingLevel = 3 }: { event: EventView; headingLevel?: 2 | 3 }) {
  const sh = event.show;
  const H = (headingLevel === 2 ? 'h2' : 'h3') as 'h3';
  return (
    <article class="event-block" aria-label={sh.label}>
      <div class="event-main">
        {sh.name && <H class="name event-title">{sh.name}</H>}
        {sh.performers && <p class="event-perf dim">{sh.performers}</p>}
        <p class="event-when">{sh.when}</p>
        {event.fromSnapshot ? (
          <p class="faint event-meta">no longer listed</p>
        ) : (
          <p class="event-meta">
            <span class="dim">{sh.price}</span>
            {event.soldOut && <span class="tag sold-out">sold out</span>}
          </p>
        )}
        {sh.link && (
          <a class="event-link" href={sh.link.href} target="_blank" rel="noopener noreferrer">
            {sh.link.label}
            <span class="sr-only"> for {sh.label} (opens in a new tab)</span>
            <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.4">
              <path d="M4.5 2.5h5v5M9.5 2.5L3 9" stroke-linecap="round" />
            </svg>
          </a>
        )}
      </div>
      <SaveControls event={event} />
    </article>
  );
}

interface SheetCommon {
  open: boolean;
  full?: boolean;
  onFullChange?: (full: boolean) => void;
  onClose: () => void;
  onScroll?: (y: number) => void;
}

function VenueHeader({ name, address }: { name: string; address: string | null }) {
  return (
    <>
      <h2 class="name">{name}</h2>
      {address && <p>{address}</p>}
    </>
  );
}

/** One event in a bottom sheet, plus "show on map" (switches to the map and asks it to focus the venue). */
export function EventSheet({ event, canShowOnMap = true, ...s }: SheetCommon & { event: EventView | null; canShowOnMap?: boolean }) {
  return (
    <Sheet
      open={s.open && !!event}
      full={s.full}
      onFullChange={s.onFullChange}
      onClose={s.onClose}
      onScroll={s.onScroll}
      label={event ? event.show.label : 'Event'}
      header={event && <VenueHeader name={event.venueName} address={event.venueAddress} />}
    >
      {event && (
        <>
          <EventBlock event={event} />
          {canShowOnMap && !event.fromSnapshot && (
            <button class="btn show-on-map" onClick={() => requestMapFocus(event.venueId, event.id)}>
              <svg width="16" height="16" viewBox="0 0 26 26" aria-hidden="true" fill="none">
                <circle cx="13" cy="13" r="9.5" stroke="currentColor" stroke-width="1.6" opacity=".6" />
                <circle cx="13" cy="13" r="4.6" fill="currentColor" />
              </svg>
              show on map
            </button>
          )}
        </>
      )}
    </Sheet>
  );
}

/**
 * The map's dot sheet: venue name + address, then `events` in the order given (the map passes the venue's
 * events today, sorted with `compareByStart`). `children` render under the list (e.g. a note when empty).
 */
export function VenueSheet({ venue, events, emptyNote, children, ...s }: SheetCommon & { venue: Venue | null; events: AppEvent[]; emptyNote?: string; children?: ComponentChildren }) {
  return (
    <Sheet
      open={s.open && !!venue}
      full={s.full}
      onFullChange={s.onFullChange}
      onClose={s.onClose}
      onScroll={s.onScroll}
      label={venue?.name ?? 'Venue'}
      header={venue && <VenueHeader name={venue.name} address={venue.address} />}
    >
      {venue && (
        <ol class="event-list" aria-label={`Shows at ${venue.name}`}>
          {events.map((e) => (
            <li key={e.id}>
              <EventBlock event={viewOf(e, venue)} />
            </li>
          ))}
          {!events.length && <li class="faint event-none">{emptyNote ?? 'No more shows here today.'}</li>}
        </ol>
      )}
      {children}
    </Sheet>
  );
}

/** Date + start in two lines for list rows: ['Sat Dec 12', '8:00 PM' | 'time not listed']. */
export function whenLines(v: Pick<EventView, 'show'>): [string, string] {
  return [v.show.day, v.show.time];
}
