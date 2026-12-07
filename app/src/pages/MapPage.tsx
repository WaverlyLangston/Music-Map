import { Page } from './Page';
import { SearchBar } from '../components/SearchBar';
import { Sheet } from '../components/Sheet';
import { Star } from '../components/Star';
import { showToast } from '../components/Toast';
import { session, updatePage, setScroll } from '../state/session';
import { openLayer, closeLayer, patchTopLayer } from '../state/history';
import { formatDate, todayDate } from '../logic/time';
import { useState } from 'preact/hooks';
import './pages.css';

/**
 * Map page — placeholder for milestone 4 (the Dusk map). Shows the Dusk background, the floating search bar in
 * its final position, the reset button, and a sample dot sheet so the sheet/back behaviour can be tried.
 */
export function MapPage({ visible }: { visible: boolean }) {
  const s = session.value;
  const sheet = s.layers.map.find((l) => l.kind === 'sheet');
  const [demoStar, setDemoStar] = useState(false);

  return (
    <Page id="map" visible={visible} label="Map" class="map-page">
      <div class="map-canvas" aria-hidden="true">
        <div class="map-static" />
        <div class="you-dot" />
      </div>

      <SearchBar
        class="map-search"
        label="Search venues or NYC addresses"
        value={s.map.searchText}
        onInput={(v) => updatePage('map', { searchText: v })}
        onSubmit={(v) => v.trim() && showToast('Search moves the origin once the map is built (milestone 4).')}
      />

      <div class="placeholder map-note card">
        <h1>The map goes here</h1>
        <p>
          Milestone 4: a tilted Dusk map of the shows closest to you {formatDate(todayDate())} — walking routes on real
          streets, glossy subway tubes, NYC street signs and cards with venue, acts, time and walk minutes. Tap a dot for
          its route and sheet.
        </p>
        <button class="btn" onClick={() => openLayer({ kind: 'sheet', id: 'dot:sample' })}>
          Preview a dot sheet
        </button>
      </div>

      <button
        class="icon-btn card map-reset"
        aria-label="Reset view"
        onClick={() => {
          updatePage('map', { searchText: '', selectedVenue: null, camera: null });
          showToast('View reset');
        }}
      >
        <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6">
          <circle cx="12" cy="12" r="3" fill="currentColor" stroke="none" />
          <path d="M12 3v3M12 18v3M3 12h3M18 12h3" stroke-linecap="round" />
          <circle cx="12" cy="12" r="7" />
        </svg>
      </button>

      <Sheet
        open={!!sheet}
        full={!!sheet?.full}
        onFullChange={(full) => patchTopLayer({ full }, 'map')}
        onClose={() => closeLayer('map')}
        label="Sample venue"
        header={
          <>
            <h2 class="name">Sample venue</h2>
            <p>123 Example St, Manhattan</p>
          </>
        }
        onScroll={(y) => setScroll('sheet:map', y)}
      >
        <div class="sample-event">
          <div class="sample-row">
            <div>
              <div class="name sample-act">First Act, Second Act</div>
              <div class="dim">{formatDate(todayDate())} · 8:00 PM</div>
              <div class="faint">price not listed</div>
            </div>
            <Star on={demoStar} onToggle={setDemoStar} label="sample event" />
          </div>
          <p class="placeholder">
            The real dot sheet (milestone 4) lists the venue's events today in start order with performers, time, price,
            ticket link, star and "attended?". Drag the handle up for full height; drag down, press Esc or use the back
            gesture to close.
          </p>
        </div>
      </Sheet>
    </Page>
  );
}
