/**
 * Where a tapped venue's details go (Waverly, 2026-12-20): by default the dot sheet (half the phone screen);
 * with `?details=card` an alternative for comparison: one compact card docked at the bottom centre of the map is the
 * only place for the details (no sheet), and the camera frames the walking route in the space above it.
 * Phone and the provisional desktop layout only; `?layout=a|b` keep their dot sheet panels.
 */
import { layout, type Layout } from './layout';

const asked = typeof location !== 'undefined' && new URLSearchParams(location.search).get('details') === 'card';

export const detailsInCard = (l: Layout = layout.value): boolean => asked && (l === 'phone' || l === 'desktop');
