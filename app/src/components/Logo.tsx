import './shell.css';

/**
 * "Tuned In" wordmark, top left of every page: the coral "you" dot with its ring (as on the map and the map tab)
 * beside the name in Instrument Serif. Desktop layout B shows it in the top bar instead (desktop.css).
 */
export function Logo({ class: cls = '' }: { class?: string }) {
  return (
    <div class={`logo ${cls}`} role="img" aria-label="Tuned In">
      <svg class="logo-mark" width="20" height="20" viewBox="0 0 26 26" aria-hidden="true" fill="none">
        <circle cx="13" cy="13" r="10" stroke="currentColor" stroke-width="1.8" opacity=".55" />
        <circle cx="13" cy="13" r="5" fill="currentColor" />
      </svg>
      <span class="logo-word name" aria-hidden="true">
        Tuned In
      </span>
    </div>
  );
}
