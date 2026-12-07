import { useEffect, useState } from 'preact/hooks';
import { Page } from './Page';
import { SearchBar } from '../components/SearchBar';
import { session, updatePage, updateSearchFilters } from '../state/session';
import { loadAppData, type AppData } from '../data/load';
import { compareByStart, formatDate, formatTime, isFuture } from '../logic/time';
import './pages.css';

/**
 * Search page — placeholder for milestone 5. The search bar, filter row and Saved toggle keep their state for the
 * session; the list previews future events from the data files (no filtering yet) so scroll restoration can be
 * checked.
 */
export function SearchPage({ visible }: { visible: boolean }) {
  const s = session.value.search;
  const [data, setData] = useState<AppData | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    loadAppData().then(setData, () => setError(true));
  }, []);

  const future = data ? data.events.events.filter((e) => isFuture(e)).sort(compareByStart).slice(0, 80) : [];

  return (
    <Page id="search" visible={visible} label="Search">
      <div class="search-top">
        <SearchBar
          label="Search venues, performers and events"
          value={s.text}
          onInput={(v) => updatePage('search', { text: v })}
          onSubmit={() => undefined}
        />
        <div class="filters" role="group" aria-label="Filters">
          <button class="chip" disabled title="Milestone 5">venue</button>
          <button class="chip" disabled title="Milestone 5">performer</button>
          <button class="chip" disabled title="Milestone 5">today onward</button>
          <button class="chip" disabled title="Milestone 5">time</button>
          <button
            class="chip"
            aria-pressed={s.filters.saved}
            onClick={() => updateSearchFilters({ saved: !s.filters.saved })}
          >
            Saved
          </button>
        </div>
      </div>

      <div class="placeholder search-note">
        <h1>Search</h1>
        <p>
          Milestone 5: free text over venues, performers and event names; venue, performer, date and time filters; a
          Saved toggle; results one row per event (three columns on phones), tapping a row opens the event sheet.
        </p>
      </div>

      <ol class="rows" aria-label="Upcoming events (preview)">
        {error && <li class="row-empty">Event data isn't available yet.</li>}
        {!error && !data && <li class="row-empty">Loading events…</li>}
        {future.map((e) => {
          const venue = data!.venueById.get(e.v);
          return (
            <li key={e.id} class="row">
              <div class="col">
                <div class="name row-venue">{venue?.name ?? 'Venue'}</div>
                {e.name && <div class="faint row-sub">{e.name}</div>}
              </div>
              <div class="col dim">
                {e.performers.slice(0, 3).join(', ')}
                {e.performers.length > 3 && ` +${e.performers.length - 3} more`}
              </div>
              <div class="col">
                <div>{formatDate(e.startAt ? e.startAt.slice(0, 10) : e.date)}</div>
                <div>{e.startAt ? formatTime(e.startAt.slice(11, 16)) : 'time not listed'}</div>
                <div class="faint">{e.price ? (e.price.toLowerCase() === 'free' ? 'free' : e.price) : 'price not listed'}</div>
              </div>
            </li>
          );
        })}
      </ol>
    </Page>
  );
}
