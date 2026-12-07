import { Page } from './Page';
import { Subpage } from '../components/Subpage';
import { SidePanel, MENU_WIDTH, SECOND_WIDTH } from '../components/SidePanel';
import { session } from '../state/session';
import { openLayer, closeLayer, patchTopLayer } from '../state/history';
import './pages.css';

const SECTIONS = [
  { id: 'upcoming', title: 'Upcoming', empty: 'Nothing saved yet. Star a show on the map or in search and it appears here.' },
  { id: 'history', title: 'Recent shows', empty: 'Shows you mark as attended appear here, most recent first.' },
  { id: 'performers', title: 'Performers seen', empty: 'Performers from the shows you attended, with times seen and last seen.' },
] as const;

const MENU = [
  { id: 'profile', label: 'Profile' },
  { id: 'app-settings', label: 'App settings' },
  { id: 'account-settings', label: 'Account settings' },
  { id: 'sign-in', label: 'Sign in' },
  { id: 'about', label: 'About & data' },
] as const;

/**
 * Profile page — placeholder for milestone 6. Section titles open their full-list subpages and the account button
 * opens the side menu and its second panel, so the history/back behaviour can be tried now.
 */
export function ProfilePage({ visible }: { visible: boolean }) {
  const layers = session.value.layers.profile;
  const subpage = layers.find((l) => l.kind === 'subpage');
  const menuOpen = layers.some((l) => l.kind === 'panel' && l.id === 'account');
  const second = layers.find((l) => l.kind === 'panel' && l.id.startsWith('account/'));
  const secondItem = second && MENU.find((m) => `account/${m.id}` === second.id);
  const section = subpage && SECTIONS.find((x) => x.id === subpage.id);

  return (
    <Page id="profile" visible={visible} label="Profile">
      <header class="profile-head">
        <h1 class="name">Your shows</h1>
        <button class="icon-btn" aria-label="Account menu" aria-haspopup="dialog" onClick={() => openLayer({ kind: 'panel', id: 'account' }, 'profile')}>
          <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6">
            <circle cx="12" cy="12" r="9" />
            <circle cx="12" cy="10" r="3" />
            <path d="M6.5 18.2c1.3-2 3.2-3 5.5-3s4.2 1 5.5 3" stroke-linecap="round" />
          </svg>
        </button>
      </header>

      {SECTIONS.map((sec) => (
        <section key={sec.id} class="profile-section" aria-labelledby={`sec-${sec.id}`}>
          <h2 id={`sec-${sec.id}`}>
            <button class="section-title" onClick={() => openLayer({ kind: 'subpage', id: sec.id }, 'profile')}>
              <span class="name">{sec.title}</span>
              <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8">
                <path d="M9 5l7 7-7 7" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </button>
          </h2>
          <p class="faint section-empty">{sec.empty}</p>
        </section>
      ))}

      <p class="placeholder profile-note">
        Milestone 6 fills these lists (first five each), the "attended?" checkbox and the "Did you go?" prompt. Saves stay
        on this device until accounts arrive.
      </p>

      {section && (
        <Subpage title={section.title} onBack={() => closeLayer('profile')} scrollKey={`profile/${section.id}`}>
          <p class="faint">{section.empty}</p>
          <p class="placeholder">The full, long-scroll list goes here (milestone 6). Back returns to your profile.</p>
        </Subpage>
      )}

      <SidePanel open={menuOpen} onClose={() => closeLayer('profile')} label="Account menu" width={MENU_WIDTH}>
        <nav class="menu" aria-label="Account">
          {MENU.map((m) => (
            <button key={m.id} class={`menu-item${second?.id === `account/${m.id}` ? ' is-active' : ''}`} onClick={() => (second ? patchTopLayer({ id: `account/${m.id}` }, 'profile') : openLayer({ kind: 'panel', id: `account/${m.id}` }, 'profile'))}>
              {m.label}
            </button>
          ))}
          <div class="menu-item faint" aria-disabled="true">
            Subscription <span class="tag">later</span>
          </div>
        </nav>
      </SidePanel>

      <SidePanel
        open={!!secondItem}
        onClose={() => closeLayer('profile')}
        label={secondItem?.label ?? ''}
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
          <h2 class="name">{secondItem?.label}</h2>
        </header>
        <p class="placeholder">
          {secondItem?.id === 'sign-in'
            ? 'Sign in with an email link once accounts are connected (milestone 7). Until then everything works in guest mode on this device.'
            : 'Placeholder — contents to be decided.'}
        </p>
      </SidePanel>
    </Page>
  );
}
