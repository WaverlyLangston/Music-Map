// Generates the PWA icons (coral "you" dot with a ring on plum) into public/icons/ and public/favicon.svg.
// Run: npm run icons   (uses sharp, a dev dependency). The PNGs are committed, so builds don't need to run this.
import sharp from 'sharp';
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const pub = join(dirname(fileURLToPath(import.meta.url)), '..', 'public');
mkdirSync(join(pub, 'icons'), { recursive: true });

// `pad` shrinks the mark for maskable icons (safe zone = central 80%).
const svg = (size, { pad = 1, round = true } = {}) => {
  const c = size / 2;
  const r = (v) => (v * size * pad).toFixed(2);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}">
  <defs><radialGradient id="g" cx="50%" cy="50%" r="50%">
    <stop offset="0" stop-color="#F2917E" stop-opacity=".35"/><stop offset="1" stop-color="#F2917E" stop-opacity="0"/>
  </radialGradient></defs>
  <rect width="${size}" height="${size}" rx="${round ? size * 0.22 : 0}" fill="#1C1824"/>
  <circle cx="${c}" cy="${c}" r="${r(0.36)}" fill="url(#g)"/>
  <circle cx="${c}" cy="${c}" r="${r(0.27)}" fill="none" stroke="#F2917E" stroke-opacity=".6" stroke-width="${r(0.035)}"/>
  <circle cx="${c}" cy="${c}" r="${r(0.13)}" fill="#F2917E"/>
</svg>`;
};

const out = [
  ['icons/icon-192.png', 192, { round: false }],
  ['icons/icon-512.png', 512, { round: false }],
  ['icons/icon-maskable-512.png', 512, { pad: 0.8, round: false }],
  ['icons/apple-touch-icon.png', 180, { round: false }],
];
for (const [file, size, opts] of out) {
  await sharp(Buffer.from(svg(size, opts))).png({ compressionLevel: 9 }).toFile(join(pub, file));
  console.log('wrote', file);
}
writeFileSync(join(pub, 'favicon.svg'), svg(64));
console.log('wrote favicon.svg');
