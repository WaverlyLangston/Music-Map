import { useEffect, useMemo, useRef } from 'preact/hooks';
import { Page } from './Page';
import { SearchBar } from '../components/SearchBar';
import { EventRow, EventRowHead } from '../components/EventRow';
import { EventSheet } from '../components/EventSheet';
import { session, updatePage, updateSearchFilters, setScroll, SEARCH_PAGE_SIZE, type SearchFilters, type SearchPageState } from '../state/session';
import { openLayer, closeLayer, patchTopLayer } from '../state/history';
import { saves, isStarred } from '../state/saves';
import { appData, appDataError, ensureAppData } from '../data/store';
import { filterEvents, hasActiveFilters, suggestions } from '../logic/search';
import { viewOf, viewOfSnapshot, type EventView } from '../logic/events';
import { formatDate, formatTime, isFuture, now, todayDate } from '../logic/time';
import { Logo } from '../components/Logo';
import './pages.css';

type FilterId = NonNullable<SearchPageState['openFilter']>;

function scrollTop() {
  const el = document.getElementById('page-search');
  if (el) el.scrollTop = 0;
}

function setText(text: string) {
  updatePage('search', { text, limit: SEARCH_PAGE_SIZE });
}

function setFilters(patch: Partial<SearchFilters>) {
  updateSearchFilters(patch);
  updatePage('search', { limit: SEARCH_PAGE_SIZE });
  scrollTop();
}

const shortDate = (d: string) => formatDate(d).replace(/^\w+ /, '');

function chipLabel(id: FilterId, f: SearchFilters): string {
  switch (id) {
    case 'venue':
      return f.venue.trim() ? `venue: ${f.venue.trim()}` : 'venue';
    case 'performer':
      return f.performer.trim() ? `performer: ${f.performer.trim()}` : 'performer';
    case 'date':
      if (f.dateFrom && f.dateTo) return f.dateFrom === f.dateTo ? shortDate(f.dateFrom) : `${shortDate(f.dateFrom)} – ${shortDate(f.dateTo)}`;
      if (f.dateFrom) return `from ${shortDate(f.dateFrom)}`;
      if (f.dateTo) return `today – ${shortDate(f.dateTo)}`;
      return 'date';
    case 'time':
      if (f.after && f.before) return `${formatTime(f.after)} – ${formatTime(f.before)}`;
      if (f.after) return `after ${formatTime(f.after)}`;
      if (f.before) return `before ${formatTime(f.before)}`;
      return 'time';
  }
}

function isSet(id: FilterId, f: SearchFilters): boolean {
  if (id === 'venue') return !!f.venue.trim();
  if (id === 'performer') return !!f.performer.trim();
  if (id === 'date') return !!(f.dateFrom || f.dateTo);
  return !!(f.after || f.before);
}

const CLEAR: Record<FilterId, Partial<SearchFilters>> = {
  venue: { venue: '' },
  performer: { performer: '' },
  date: { dateFrom: null, dateTo: null },
  time: { after: null, before: null },
};

function FilterEditor({ id, f, lists, maxDate }: { id: FilterId; f: SearchFilters; lists: { venues: string[]; performers: string[] }; maxDate: string | undefined }) {
  const today = todayDate();
  const field = (label: string, input: preact.JSX.Element) => (
    <label class="filter-field">
      <span>{label}</span>
      {input}
    </label>
  );
  return (
    <div class="filter-editor card" id="filter-editor" role="group" aria-label={`${id} filter`}>
      {id === 'venue' &&
        field(
          'Venue',
          <input type="text" list="dl-venues" autocomplete="off" value={f.venue} placeholder="any venue" onInput={(e) => setFilters({ venue: (e.currentTarget as HTMLInputElement).value })} />,
        )}
      {id === 'performer' &&
        field(
          'Performer',
          <input type="text" list="dl-performers" autocomplete="off" value={f.performer} placeholder="any performer" onInput={(e) => setFilters({ performer: (e.currentTarget as HTMLInputElement).value })} />,
        )}
      {id === 'date' && (
        <>
          {field('From', <input type="date" min={today} max={maxDate} value={f.dateFrom ?? ''} onInput={(e) => setFilters({ dateFrom: (e.currentTarget as HTMLInputElement).value || null })} />)}
          {field('To', <input type="date" min={f.dateFrom ?? today} max={maxDate} value={f.dateTo ?? ''} onInput={(e) => setFilters({ dateTo: (e.currentTarget as HTMLInputElement).value || null })} />)}
        </>
      )}
      {id === 'time' && (
        <>
          {field('Starts after', <input type="time" value={f.after ?? ''} onInput={(e) => setFilters({ after: (e.currentTarget as HTMLInputElement).value || null })} />)}
          {field('Starts before', <input type="time" value={f.before ?? ''} onInput={(e) => setFilters({ before: (e.currentTarget as HTMLInputElement).value || null })} />)}
        </>
      )}
      <div class="filter-actions">
        <button class="btn" disabled={!isSet(id, f)} onClick={() => setFilters(CLEAR[id])}>
          clear
        </button>
        <button class="btn" onClick={() => updatePage('search', { openFilter: null })}>
          done
        </button>
      </div>
      {id === 'time' && <p class="faint filter-note">Shows without a listed time are left out while a time is set.</p>}
      <datalist id="dl-venues">{id === 'venue' && lists.venues.map((v) => <option key={v} value={v} />)}</datalist>
      <datalist id="dl-performers">{id === 'performer' && lists.performers.map((v) => <option key={v} value={v} />)}</datalist>
    </div>
  );
}

/** Search page: free text + filters over all future events; rows open the event sheet. */
export function SearchPage({ visible }: { visible: boolean }) {
  const s = session.value.search;
  const f = s.filters;
  const data = appData.value;
  const rows = saves.value;
  const layer = session.value.layers.search.find((l) => l.kind === 'sheet');
  const sentinel = useRef<HTMLLIElement>(null);

  useEffect(ensureAppData, []);

  const at = now();
  const minute = at.toISOString().slice(0, 16);
  const futureCount = useMemo(() => (data ? data.events.events.filter((e) => isFuture(e, at)).length : 0), [data, minute]);
  const lists = useMemo(() => (data ? suggestions(data.events.events, data.venueById, at) : { venues: [], performers: [] }), [data, minute]);
  const results = useMemo(
    () =>
      data
        ? filterEvents({ events: data.events.events, venueById: data.venueById, index: data.index, text: s.text, filters: f, starred: (id) => isStarred(id, rows), at })
        : [],
    [data, s.text, f, f.saved ? rows : null, minute],
  );
  const shown = results.slice(0, s.limit);

  // Grow the list as the end comes into view.
  useEffect(() => {
    const el = sentinel.current;
    if (!el || !visible || typeof IntersectionObserver === 'undefined') return;
    const io = new IntersectionObserver(
      (entries) => {
        if (entries.some((x) => x.isIntersecting)) updatePage('search', { limit: session.value.search.limit + SEARCH_PAGE_SIZE });
      },
      { rootMargin: '600px 0px' },
    );
    io.observe(el);
    return () => io.disconnect();
  }, [visible, shown.length, results.length]);

  const sheetEvent: EventView | null = (() => {
    if (!layer || !layer.id.startsWith('event:')) return null;
    const id = layer.id.slice(6);
    const e = data?.eventById.get(id);
    if (e) return viewOf(e, data!.venueById.get(e.v));
    const r = rows[id];
    return r ? viewOfSnapshot(r) : null;
  })();

  const open = (id: string) => openLayer({ kind: 'sheet', id: `event:${id}` }, 'search');
  const active = hasActiveFilters(s.text, f);

  let empty: preact.JSX.Element | null = null;
  if (appDataError.value) {
    empty = (
      <div class="empty">
        <p class="name empty-title">Event data isn't available</p>
        <p class="dim">Check your connection and try again.</p>
        <button class="btn" onClick={ensureAppData}>
          try again
        </button>
      </div>
    );
  } else if (!data) {
    empty = <p class="empty faint">Loading shows…</p>;
  } else if (!futureCount) {
    empty = (
      <div class="empty">
        <p class="name empty-title">no shows loaded yet</p>
        <p class="dim">The listings run through {formatDate(data.events.range.to)}. New dates appear after the next data update.</p>
      </div>
    );
  } else if (!results.length && f.saved && !s.text.trim() && !isSet('venue', f) && !isSet('performer', f) && !isSet('date', f) && !isSet('time', f)) {
    empty = (
      <div class="empty">
        <p class="name empty-title">nothing saved yet</p>
        <p class="dim">Tap the star on any show to save it. Saved shows stay on this device.</p>
      </div>
    );
  } else if (!results.length) {
    empty = (
      <div class="empty">
        <p class="name empty-title">no shows match</p>
        <p class="dim">Try fewer words or loosen a filter.</p>
        <button
          class="btn"
          onClick={() => {
            setText('');
            setFilters({ venue: '', performer: '', dateFrom: null, dateTo: null, after: null, before: null, saved: false });
          }}
        >
          clear search
        </button>
      </div>
    );
  }

  return (
    <Page id="search" visible={visible} label="Search">
      <div class="search-top">
        <Logo class="page-logo" />
        <SearchBar
          label="Search venues, performers and events"
          value={s.text}
          onInput={(v) => {
            setText(v);
            scrollTop();
          }}
          onSubmit={() => (document.activeElement as HTMLElement | null)?.blur()}
        />
        <div class="filters" role="group" aria-label="Filters">
          {(['venue', 'performer', 'date', 'time'] as FilterId[]).map((id) => (
            <button
              key={id}
              class={`chip${isSet(id, f) ? ' is-set' : ''}`}
              aria-expanded={s.openFilter === id}
              aria-controls={s.openFilter === id ? 'filter-editor' : undefined}
              onClick={() => updatePage('search', { openFilter: s.openFilter === id ? null : id })}
            >
              {chipLabel(id, f)}
            </button>
          ))}
          <button class="chip" aria-pressed={f.saved} onClick={() => setFilters({ saved: !f.saved })}>
            <svg width="13" height="13" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 3.2l2.6 5.5 6 .8-4.4 4.1 1.1 5.9L12 16.6l-5.3 2.9 1.1-5.9-4.4-4.1 6-.8z" fill={f.saved ? 'currentColor' : 'none'} stroke="currentColor" stroke-width="2" stroke-linejoin="round" />
            </svg>
            Saved
          </button>
        </div>
        {s.openFilter && <FilterEditor id={s.openFilter} f={f} lists={lists} maxDate={data?.events.range.to} />}
      </div>

      <div class="results">
        {/* no visible count (design 2026-12-11); screen readers still hear the number of results when filtering */}
        <p class="sr-only" role="status" aria-live="polite">
          {data && active && results.length ? `${results.length} ${results.length === 1 ? 'show' : 'shows'}` : ''}
        </p>
        {empty ?? (
          <>
            <EventRowHead />
            <ol class="erows" aria-label="Shows">
              {shown.map((e) => (
                <EventRow key={e.id} event={viewOf(e, data!.venueById.get(e.v))} onOpen={open} />
              ))}
              {shown.length < results.length && (
                <li ref={sentinel} class="more">
                  <button class="btn" onClick={() => updatePage('search', { limit: s.limit + SEARCH_PAGE_SIZE })}>
                    show more ({results.length - shown.length} left)
                  </button>
                </li>
              )}
            </ol>
          </>
        )}
      </div>

      <EventSheet
        open={!!layer}
        event={sheetEvent}
        full={!!layer?.full}
        onFullChange={(full) => patchTopLayer({ full }, 'search')}
        onClose={() => closeLayer('search')}
        onScroll={(y) => setScroll(`sheet:search`, y)}
      />
    </Page>
  );
}
