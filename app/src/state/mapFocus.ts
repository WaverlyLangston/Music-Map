/**
 * "Show on map": an event sheet on the search or profile page asks the map page to focus a venue.
 *
 * The request lives in the session store (`session.value.map.focusRequest`), so it survives a reload. The map page
 * watches it, focuses the venue (route, card, dot sheet — opening the event if `eventId` is given) and then calls
 * `consumeMapFocus()` so it runs once.
 *
 *   const req = session.value.map.focusRequest;
 *   useEffect(() => { if (req) { focusVenue(req.venueId, req.eventId); consumeMapFocus(); } }, [req?.seq]);
 */
import { session, updatePage, type MapFocusRequest } from './session';
import { goTo } from './history';

/** Ask the map to focus a venue and switch to the map tab. */
export function requestMapFocus(venueId: string, eventId: string | null = null): void {
  const prev = session.value.map.focusRequest;
  updatePage('map', { focusRequest: { venueId, eventId, seq: (prev?.seq ?? 0) + 1 } });
  goTo('map');
}

/** Take the pending request (map page), clearing it. */
export function consumeMapFocus(): MapFocusRequest | null {
  const req = session.value.map.focusRequest;
  if (req) updatePage('map', { focusRequest: null });
  return req;
}
