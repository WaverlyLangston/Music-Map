import type { PageId } from '../state/session';
import './shell.css';

const ITEMS: { id: PageId; label: string; icon: () => preact.JSX.Element }[] = [
  {
    id: 'profile',
    label: 'Profile',
    icon: () => (
      <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6">
        <circle cx="12" cy="8.5" r="3.6" />
        <path d="M4.8 20c.9-3.6 3.8-5.6 7.2-5.6s6.3 2 7.2 5.6" stroke-linecap="round" />
      </svg>
    ),
  },
  {
    id: 'map',
    label: 'Map',
    icon: () => (
      // The "you" dot with its ring, as on the map.
      <svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true" fill="none">
        <circle cx="13" cy="13" r="9.5" stroke="currentColor" stroke-width="1.5" opacity=".55" />
        <circle cx="13" cy="13" r="4.6" fill="currentColor" />
      </svg>
    ),
  },
  {
    id: 'search',
    label: 'Search',
    icon: () => (
      <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6">
        <circle cx="10.5" cy="10.5" r="6" />
        <path d="M15 15l5 5" stroke-linecap="round" />
      </svg>
    ),
  },
];

/**
 * Bottom bar: profile (left), map (centre, default), search (right). Desktop layouts restyle the same bar (centred
 * bottom bar; layout A: left rail; layout B: top bar with brand and labels).
 */
export function NavBar({ page, onSelect }: { page: PageId; onSelect: (p: PageId) => void }) {
  return (
    <nav class="navbar" aria-label="Main">
      {/* brand: shown only in desktop layout B's top bar */}
      <span class="nav-brand name" aria-hidden="true">Tuned in</span>
      {ITEMS.map((it) => (
        <button
          key={it.id}
          class={`nav-item${page === it.id ? ' is-active' : ''}`}
          aria-label={it.label}
          aria-current={page === it.id ? 'page' : undefined}
          onClick={() => onSelect(it.id)}
        >
          {it.icon()}
          <span class="nav-label" aria-hidden="true">{it.label}</span>
        </button>
      ))}
    </nav>
  );
}
