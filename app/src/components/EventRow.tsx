/**
 * One result row (search results, profile lists).
 * Wide (>= 760 px): star · venue (event name below) · performers · date & start · link · price.
 * Phone: star + three columns — venue / event name; performers; date-time with price below.
 * The whole row opens the event sheet; the venue name is the row's keyboard-focusable button.
 */
import { Star } from './Star';
import { saves, toggleStar } from '../state/saves';
import { snapshotOf, performersLine, priceText, eventLink, eventTitle, type EventView } from '../logic/events';
import { whenLines } from './EventSheet';
import './event.css';

export function EventRow({ event, onOpen }: { event: EventView; onOpen: (id: string) => void }) {
  const row = saves.value[event.id];
  const starred = !!row?.starred_at;
  const [day, time] = whenLines(event);
  const link = eventLink(event);
  const price = event.fromSnapshot ? '' : priceText(event.price);
  return (
    <li class="erow" onClick={() => onOpen(event.id)}>
      <div class="erow-star">
        <Star on={starred} size={18} label={`${eventTitle(event)} at ${event.venueName}`} onToggle={(on) => toggleStar(event.id, row?.snapshot ?? snapshotOf(event), on)} />
      </div>
      <div class="c c-venue">
        <button
          class="erow-open name"
          onClick={(e) => {
            e.stopPropagation();
            onOpen(event.id);
          }}
        >
          {event.venueName}
        </button>
        {event.name && <div class="erow-sub dim">{event.name}</div>}
      </div>
      <div class="c c-perf">{performersLine(event.performers) || <span class="faint">not listed</span>}</div>
      <div class="c c-when">
        <div>{day}</div>
        <div class={event.startAt ? '' : 'faint'}>{time}</div>
        <div class="price-inline faint">
          {price}
          {event.soldOut && <span class="tag sold-out">sold out</span>}
        </div>
      </div>
      <div class="c c-link">
        {link && (
          <a href={link.href} target="_blank" rel="noopener noreferrer" onClick={(e) => e.stopPropagation()}>
            {link.label}
            <span class="sr-only"> for {eventTitle(event)} (opens in a new tab)</span>
          </a>
        )}
      </div>
      <div class="c c-price">
        {price}
        {event.soldOut && <span class="tag sold-out">sold out</span>}
      </div>
    </li>
  );
}

/** Column headings for the wide table (hidden on phones). */
export function EventRowHead() {
  return (
    <div class="erow erow-head" aria-hidden="true">
      <div />
      <div class="c">venue</div>
      <div class="c">performers</div>
      <div class="c">date &amp; start</div>
      <div class="c">link</div>
      <div class="c">price</div>
    </div>
  );
}
