/**
 * The Dusk basemap style: very dark and quiet. Water a deeper plum, parks barely there, streets faint (the static
 * covers them except near the origin), no labels (so no glyph server). Route streets, stubs, dots and line circles
 * are GeoJSON layers on top; the static and the subway tubes are custom layers inserted by the engine.
 */
import type { StyleSpecification } from 'maplibre-gl';

export const BG = '#1C1824';
export const INK = '#EFE6DA';

const empty = { type: 'geojson', data: { type: 'FeatureCollection', features: [] } } as const;

export function duskStyle(pmtilesUrl: string): StyleSpecification {
  return {
    version: 8,
    sources: {
      nyc: { type: 'vector', url: `pmtiles://${pmtilesUrl}`, attribution: '© OpenStreetMap contributors' },
      routes: { ...empty, lineMetrics: true },
      stubs: { ...empty, lineMetrics: true },
      dots: { ...empty },
      circles: { ...empty },
    },
    layers: [
      { id: 'bg', type: 'background', paint: { 'background-color': BG } },
      // Translucent fills draw in MapLibre's translucent pass, i.e. after the tube layer, so tubes read beneath them.
      { id: 'water', type: 'fill', source: 'nyc', 'source-layer': 'water', paint: { 'fill-color': '#130F1A', 'fill-opacity': 0.82, 'fill-antialias': false } },
      {
        id: 'park',
        type: 'fill',
        source: 'nyc',
        'source-layer': 'park',
        filter: ['match', ['get', 'kind'], ['park', 'garden', 'wood', 'grass', 'golf_course', 'cemetery', 'nature_reserve', 'recreation_ground'], true, false],
        paint: { 'fill-color': '#221D2A', 'fill-opacity': 0.6, 'fill-antialias': false },
      },
      {
        id: 'street',
        type: 'line',
        source: 'nyc',
        'source-layer': 'street',
        filter: ['match', ['get', 'class'], ['service', 'path'], false, true],
        layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: {
          'line-color': '#3E3749',
          'line-opacity': 0.6,
          'line-width': [
            'interpolate', ['exponential', 1.6], ['zoom'],
            12, ['match', ['get', 'class'], ['motorway', 'trunk', 'primary'], 1.2, ['secondary', 'tertiary'], 0.8, 0.4],
            16, ['match', ['get', 'class'], ['motorway', 'trunk', 'primary'], 5, ['secondary', 'tertiary'], 3.5, 2.2],
          ],
        },
      },
      {
        id: 'stubs',
        type: 'line',
        source: 'stubs',
        layout: { 'line-cap': 'butt', 'line-join': 'round' },
        paint: {
          'line-width': 2.2,
          'line-opacity': 0,
          'line-opacity-transition': { duration: 300 },
          'line-gradient': ['interpolate', ['linear'], ['line-progress'], 0, 'rgba(239,230,218,0.8)', 0.55, 'rgba(239,230,218,0.45)', 1, 'rgba(239,230,218,0)'],
        },
      },
      {
        id: 'route-shadow',
        type: 'line',
        source: 'routes',
        layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': '#07050B', 'line-width': 9, 'line-blur': 6, 'line-opacity': 0, 'line-opacity-transition': { duration: 300 }, 'line-translate': [0, 1.5] },
      },
      {
        id: 'route',
        type: 'line',
        source: 'routes',
        layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': INK, 'line-width': 3, 'line-opacity': 0, 'line-opacity-transition': { duration: 300 } },
      },
      // Line circles: a flat opening into the tube (lies on the street, in perspective) with an upright, readable
      // line disc standing in it.
      {
        id: 'line-openings',
        type: 'symbol',
        source: 'circles',
        layout: {
          'icon-image': ['concat', 'lo-', ['get', 'ref']],
          'icon-size': 1,
          'icon-pitch-alignment': 'map',
          'icon-rotation-alignment': 'map',
          'icon-allow-overlap': true,
          'icon-ignore-placement': true,
        },
        paint: { 'icon-opacity': 0, 'icon-opacity-transition': { duration: 300 } },
      },
      {
        id: 'line-circles',
        type: 'symbol',
        source: 'circles',
        layout: {
          'icon-image': ['concat', 'lc-', ['get', 'ref']],
          'icon-size': 1,
          'icon-anchor': 'bottom',
          'icon-offset': [0, 7],
          'icon-pitch-alignment': 'viewport',
          'icon-rotation-alignment': 'viewport',
          'icon-allow-overlap': true,
          'icon-ignore-placement': true,
        },
        paint: { 'icon-opacity': 0, 'icon-opacity-transition': { duration: 300 } },
      },
      {
        id: 'dots-glow',
        type: 'circle',
        source: 'dots',
        paint: {
          'circle-radius': 13,
          'circle-blur': 1,
          'circle-color': '#F6D7C2',
          'circle-opacity': 0,
          'circle-opacity-transition': { duration: 300 },
          'circle-pitch-alignment': 'viewport',
          'circle-pitch-scale': 'viewport',
        },
      },
      {
        id: 'dots',
        type: 'circle',
        source: 'dots',
        paint: {
          'circle-radius': ['case', ['==', ['get', 'comp'], 1], 3.6, 2.6],
          'circle-color': INK,
          'circle-opacity': ['case', ['==', ['get', 'comp'], 1], 1, 0.5],
          'circle-opacity-transition': { duration: 300 },
          'circle-pitch-alignment': 'viewport',
          'circle-pitch-scale': 'viewport',
        },
      },
      {
        id: 'dots-ring',
        type: 'circle',
        source: 'dots',
        filter: ['==', ['get', 'comp'], 1],
        paint: {
          'circle-radius': 7.5,
          'circle-color': 'rgba(0,0,0,0)',
          'circle-stroke-color': INK,
          'circle-stroke-width': 1.3,
          'circle-stroke-opacity': 0.85,
          'circle-pitch-alignment': 'viewport',
          'circle-pitch-scale': 'viewport',
        },
      },
    ],
  };
}
