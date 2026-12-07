// Turn e2e/results/results*.json (Playwright JSON reporter; the load run writes results-load.json) into e2e/results/summary.md: one row per test and
// viewport with pass / fail / expected-fail / skipped, the first lines of each failure, soft findings and the load
// numbers. Used by .github/workflows/app-checks.yml (step summary + the app-checks branch).
import { readFileSync, writeFileSync, existsSync, readdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const DIR = join(dirname(fileURLToPath(import.meta.url)), 'results');
const strip = (s) => s.replace(/\x1b\[[0-9;]*m/g, '');
const rows = [];
const walk = (suite, file) => {
  for (const sp of suite.specs ?? []) {
    for (const t of sp.tests) {
      const res = t.results[t.results.length - 1] ?? { status: 'skipped', errors: [] };
      let status = res.status;
      if (t.expectedStatus === 'failed' && res.status === 'failed') status = 'expected-fail';
      if (t.expectedStatus === 'skipped' || res.status === 'skipped') status = 'skipped';
      const errs = (res.errors ?? []).map((e) => {
        const m = strip(e.message ?? '');
        const head = m.split('\n')[0];
        const items = m.split('\n').filter((l) => /^\s*\+\s{3}/.test(l)).map((l) => l.trim().replace(/^\+\s+/, ''));
        return items.length ? `${head} ${items.slice(0, 4).join(' ')}${items.length > 4 ? ` (+${items.length - 4})` : ''}` : head;
      });
      const notes = (t.annotations ?? []).filter((a) => a.type !== 'fail' && a.type !== 'skip').map((a) => `${a.type}: ${a.description}`);
      rows.push({ file: file ?? suite.title, title: sp.title, project: t.projectName, status, errs, notes, ms: res.duration });
    }
  }
  for (const s of suite.suites ?? []) walk(s, file ?? suite.title);
};
for (const f of readdirSync(DIR).filter((f) => /^results.*\.json$/.test(f)).sort()) {
  const r = JSON.parse(readFileSync(join(DIR, f), 'utf8'));
  for (const s of r.suites) walk(s, s.title);
}

const count = (st) => rows.filter((x) => x.status === st).length;
const mark = { passed: 'pass', failed: '**FAIL**', timedOut: '**FAIL (timeout)**', 'expected-fail': 'known gap', skipped: 'skip', interrupted: 'interrupted' };
const esc = (s) => s.replace(/\|/g, '\\|').replace(/\n/g, ' ');
let md = `# App checks — ${new Date().toISOString().slice(0, 16).replace('T', ' ')} UTC\n\n`;
md += `${count('passed')} passed · ${count('failed') + count('timedOut')} failed · ${count('expected-fail')} known gaps · ${count('skipped')} skipped\n\n`;
md += '| file | test | viewport | result | details |\n|---|---|---|---|---|\n';
for (const x of rows.filter((x) => x.status !== 'skipped')) {
  const det = [...x.errs, ...x.notes.filter((n) => !n.startsWith('load:'))].map(esc).join('<br>');
  md += `| ${x.file} | ${esc(x.title)} | ${x.project} | ${mark[x.status] ?? x.status} | ${det.slice(0, 900)} |\n`;
}
for (const f of ['load-4g.json', 'load-unthrottled.json']) {
  if (!existsSync(join(DIR, f))) continue;
  const l = JSON.parse(readFileSync(join(DIR, f), 'utf8'));
  md += `\n**Load (${l.mode})**: first map paint ${l.firstMapPaintMs} ms · full composition ${l.fullCompositionMs} ms · MapLibre first render ${l.maplibreFirstRenderMs} ms · KB at first paint ${JSON.stringify(l.kbAtFirstPaint)}\n`;
}
writeFileSync(join(DIR, 'summary.md'), md);
console.log(md);
