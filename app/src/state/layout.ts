/**
 * Screen layout (docs/app/spec.md "Desktop"). Phones get the phone layout; wide windows get the provisional desktop
 * layout. Two alternative desktop layouts for Waverly to compare sit behind a test-only URL switch:
 *   ?layout=a  — split view: slim left nav rail, a persistent left column (search / profile / dot sheet) beside the map
 *   ?layout=b  — map-centred: top bar (brand, map search, tabs), pages and sheets as a stack of right-hand panels
 * The switch only applies at desktop widths; phones always use the phone layout. The layout is mirrored to
 * `<html data-layout>` for the CSS.
 */
import { signal } from '@preact/signals';

export type Layout = 'phone' | 'desktop' | 'a' | 'b';

export const DESKTOP_QUERY = '(min-width: 900px) and (min-height: 560px)';

function compute(): Layout {
  if (typeof matchMedia === 'undefined' || !matchMedia(DESKTOP_QUERY).matches) return 'phone';
  const v = new URLSearchParams(location.search).get('layout');
  return v === 'a' || v === 'b' ? v : 'desktop';
}

export const layout = signal<Layout>(typeof window === 'undefined' ? 'phone' : compute());

/** True for the two alternative layouts, where the map stays on screen beside the other pages. */
export const mapAlwaysShown = (l: Layout = layout.value) => l === 'a' || l === 'b';

export function initLayout(): void {
  const apply = () => {
    layout.value = compute();
    document.documentElement.dataset.layout = layout.value;
  };
  apply();
  matchMedia(DESKTOP_QUERY).addEventListener('change', apply);
}
