import { useEffect } from 'preact/hooks';
import { Page } from './Page';
import { Subpage } from '../components/Subpage';
import { SidePanel, MENU_WIDTH, SECOND_WIDTH } from '../components/SidePanel';
import { EventRow, EventRowHead } from '../components/EventRow';
import { EventSheet } from '../components/EventSheet';
import { session, setScroll } from '../state/session';
import { openLayer, closeLayer, patchTopLayer } from '../state/history';
import { saves, type SaveRow } from '../state/saves';
import { appData, ensureAppData, type AppDataPlus } from '../data/store';
import { releaseBackground } from '../data/load';
import { viewOf, viewOfSnapshot, type EventView } from '../logic/events';
import { upcomingRows, attendedRows, performersSeen, type PerformerSeen } from '../logic/profile';
import { formatDate, isFuture, now } from '../logic/time';
import type { PerformersFile } from '../data/load';
import { AccountPanel } from '../components/AccountPanel';
import { account } from '../state/account';
import { Logo } from '../components/Logo';
import './pages.css';

const PREVIEW = 5;

type SectionId = 'upcoming' | 'history' | 'performers';
const SECTIONS: { id: SectionId; title: string; full: string; empty: string }[] = [
  { id: 'upcoming', title: 'Upcoming', full: 'Upcoming', empty: 'Nothing saved yet. Star a show on the map or in search and it appears here.' },
  { id: 'history', title: 'Recent shows', full: 'Shows you went to', empty: 'Shows you mark as attended appear here, most recent first.' },
  { id: 'performers', title: 'Performers seen', full: 'Performers seen', empty: 'Performers from the shows you attended, with times seen and last seen.' },
];

const MENU = [
  { id: 'profile', label: 'Profile' },
  { id: 'app-settings', label: 'App settings' },
  { id: 'account-settings', label: 'Account settings' },
  { id: 'sign-in', label: 'Sign in' },
  { id: 'about', label: 'About & data' },
  { id: 'subscription', label: 'Subscription (coming later)' },
] as const;

/** The live event when it is still in the dataset, otherwise the saved snapshot. */
function viewFor(row: SaveRow, data: AppDataPlus | null): EventView {
  const e = data?.eventById.get(row.event_id);
  return e ? viewOf(e, data!.venueById.get(e.v)) : viewOfSnapshot(row);
}

const LINK_ORDER = ['website', 'bandcamp', 'spotify', 'youtube', 'soundcloud', 'instagram'];
const rank = (k: string) => (LINK_ORDER.includes(k) ? LINK_ORDER.indexOf(k) : LINK_ORDER.length);

function PerformerCell({ p, performers }: { p: PerformerSeen; performers: PerformersFile | undefined }) {
  const known = p.pid ? performers?.[p.pid] : undefined;
  if (!known) return <div class="name perf-name">{p.name}</div>;
  const links = Object.entries(known.links ?? {})
    .filter(([, url]) => !!url)
    .sort(([a], [b]) => rank(a) - rank(b));
  return (
    <div class="perf-card">
      <div class="name perf-name">{known.name}</div>
      {links.length > 0 && (
        <ul class="perf-links" aria-label={`${known.name} links`}>
          {links.slice(0, 4).map(([kind, url]) => (
            <li key={kind}>
              <a href={url} target="_blank" rel="noopener noreferrer">
                {kind}
                <span class="sr-only"> (opens in a new tab)</span>
              </a>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function PerformerRows({ list, performers }: { list: PerformerSeen[]; performers: PerformersFile | undefined }) {
  return (
    <>
      <div class="prow prow-head" aria-hidden="true">
        <div>performer</div>
        <div>times seen</div>
        <div>last seen</div>
      </div>
      <ol class="erows" aria-label="Performers seen">
        {list.map((p) => (
          <li key={p.key} class="prow">
            <PerformerCell p={p} performers={performers} />
            <div class="dim">
              {p.times}
              <span class="faint"> {p.times === 1 ? 'time' : 'times'}</span>
            </div>
            <div class="dim">{formatDate(p.last)}</div>
          </li>
        ))}
      </ol>
    </>
  );
}

function EventRows({ list, data, onOpen }: { list: SaveRow[]; data: AppDataPlus | null; onOpen: (id: string) => void }) {
  return (
    <>
      <EventRowHead />
      <ol class="erows">
        {list.map((r) => (
          <EventRow key={r.event_id} event={viewFor(r, data)} onOpen={onOpen} />
        ))}
      </ol>
    </>
  );
}

function PanelBody({ id }: { id: string }) {
  const data = appData.value;
  if (id === 'sign-in') return <AccountPanel />;
  if (id === 'about')
    return (
      <div class="dim">
        <p>Tuned in shows live music across New York City's five boroughs: the venues, the walk, the train.</p>
        {data && (
          <p class="faint">
            Listings {formatDate(data.events.range.from)} – {formatDate(data.events.range.to)} · updated {data.events.generated_at.slice(0, 10)} ·{' '}
            {data.venues.length} venues.
          </p>
        )}
        <p class="faint">Map data © OpenStreetMap contributors.</p>
      </div>
    );
  if (id === 'subscription') return <p class="dim">Subscriptions are coming later. Everything is free for now.</p>;
  return <p class="faint">Placeholder — contents to be decided.</p>;
}

/** Profile: upcoming saves, recent shows, performers seen; account menu; full-list subpages. */
export function ProfilePage({ visible }: { visible: boolean }) {
  const layers = session.value.layers.profile;
  const data = appData.value;
  const rows = saves.value;
  useEffect(ensureAppData, []);
  // this page lists every date: don't wait for the map before loading the far-off days
  useEffect(() => {
    if (visible) releaseBackground();
  }, [visible]);

  const at = now();
  const upcoming = upcomingRows(rows, at);
  const attended = attendedRows(rows, at);
  const seen = performersSeen(attended);

  const subpage = layers.find((l) => l.kind === 'subpage');
  const menuOpen = layers.some((l) => l.kind === 'panel' && l.id === 'account');
  const second = layers.find((l) => l.kind === 'panel' && l.id.startsWith('account/'));
  const signedIn = account.value.status === 'signed-in';
  const menuLabel = (m: (typeof MENU)[number]) => (m.id === 'sign-in' && signedIn ? 'Sign out' : m.label);
  const secondItem = second && MENU.find((m) => `account/${m.id}` === second.id);
  const section = subpage && SECTIONS.find((x) => x.id === subpage.id);
  const sheet = layers.find((l) => l.kind === 'sheet' && l.id.startsWith('event:'));
  const sheetRow = sheet ? rows[sheet.id.slice(6)] : undefined;
  const sheetEvent: EventView | null = (() => {
    if (!sheet) return null;
    const id = sheet.id.slice(6);
    const e = data?.eventById.get(id);
    if (e) return viewOf(e, data!.venueById.get(e.v));
    return sheetRow ? viewOfSnapshot(sheetRow) : null;
  })();

  const openEvent = (id: string) => openLayer({ kind: 'sheet', id: `event:${id}` }, 'profile');
  const counts: Record<SectionId, number> = { upcoming: upcoming.length, history: attended.length, performers: seen.length };

  const list = (id: SectionId, n?: number) => {
    if (!counts[id]) return null;
    if (id === 'performers') return <PerformerRows list={n ? seen.slice(0, n) : seen} performers={data?.performers} />;
    const src = id === 'upcoming' ? upcoming : attended;
    return <EventRows list={n ? src.slice(0, n) : src} data={data} onOpen={openEvent} />;
  };

  return (
    <Page id="profile" visible={visible} label="Profile">
      <Logo class="page-logo page-logo-row" />
      <div class="profile-col">
        <header class="profile-head">
          <h1 class="name">Your shows</h1>
          <button
            class={`icon-btn account-btn${signedIn ? ' is-signed-in' : ''}`}
            aria-label={signedIn ? `Account menu, signed in${account.value.email ? ` as ${account.value.email}` : ''}` : 'Account menu'}
            aria-haspopup="dialog"
            onClick={() => openLayer({ kind: 'panel', id: 'account' }, 'profile')}>
            <svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6">
              <circle cx="12" cy="12" r="9" />
              <circle cx="12" cy="10" r="3" />
              <path d="M6.5 18.2c1.3-2 3.2-3 5.5-3s4.2 1 5.5 3" stroke-linecap="round" />
            </svg>
            {signedIn && <span class="account-dot" aria-hidden="true" />}
          </button>
        </header>

        {SECTIONS.map((sec) => (
          <section key={sec.id} class="profile-section" aria-labelledby={`sec-${sec.id}`}>
            <h2 id={`sec-${sec.id}`}>
              <button class="section-title" onClick={() => openLayer({ kind: 'subpage', id: sec.id }, 'profile')}>
                <span class="name">{sec.title}</span>
                {counts[sec.id] > 0 && <span class="section-count faint">{counts[sec.id]}</span>}
                <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8">
                  <path d="M9 5l7 7-7 7" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
                <span class="sr-only">, see all</span>
              </button>
            </h2>
            {list(sec.id, PREVIEW) ?? <p class="faint section-empty">{sec.empty}</p>}
          </section>
        ))}
      </div>

      {section && (
        <Subpage title={section.full} onBack={() => closeLayer('profile')} scrollKey={`profile/${section.id}`}>
          <div class="profile-col">{list(section.id) ?? <p class="faint section-empty">{section.empty}</p>}</div>
        </Subpage>
      )}

      <EventSheet
        open={!!sheet}
        event={sheetEvent}
        full={!!sheet?.full}
        onFullChange={(full) => patchTopLayer({ full }, 'profile')}
        onClose={() => closeLayer('profile')}
        onScroll={(y) => setScroll('sheet:profile', y)}
        canShowOnMap={!!sheetEvent && isFuture(sheetEvent, at)}
      />

      <SidePanel open={menuOpen} onClose={() => closeLayer('profile')} label="Account menu" width={MENU_WIDTH}>
        <nav class="menu" aria-label="Account">
          {MENU.map((m) => (
            <button
              key={m.id}
              class={`menu-item${second?.id === `account/${m.id}` ? ' is-active' : ''}${m.id === 'subscription' ? ' dim' : ''}`}
              aria-current={second?.id === `account/${m.id}` ? 'true' : undefined}
              onClick={() => (second ? patchTopLayer({ id: `account/${m.id}` }, 'profile') : openLayer({ kind: 'panel', id: `account/${m.id}` }, 'profile'))}
            >
              {menuLabel(m)}
            </button>
          ))}
        </nav>
      </SidePanel>

      <SidePanel
        open={!!secondItem}
        onClose={() => closeLayer('profile')}
        label={secondItem ? menuLabel(secondItem) : ''}
        width={SECOND_WIDTH}
        right={`clamp(0px, calc(100vw - ${SECOND_WIDTH}), ${MENU_WIDTH})`}
        level={1}
        scrim={false}
      >
        <header class="panel-head">
          <button class="icon-btn" aria-label="Back" onClick={() => closeLayer('profile')}>
            <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7">
              <path d="M15 5l-7 7 7 7" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </button>
          <h2 class="name">{secondItem && menuLabel(secondItem)}</h2>
        </header>
        <div class="panel-body">{secondItem && <PanelBody id={secondItem.id} />}</div>
      </SidePanel>
    </Page>
  );
}
