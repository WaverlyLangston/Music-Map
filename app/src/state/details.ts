/**
 * Where a tapped venue's details go (Waverly, 2026-12-23): on the venue's own card on the map, which grows to show
 * them; there is no bottom sheet on the map. The test-only desktop layouts `?layout=a|b` keep their side panels.
 */
import { layout, type Layout } from './layout';

export const detailsInCard = (l: Layout = layout.value): boolean => l === 'phone' || l === 'desktop';
