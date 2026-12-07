// End-to-end check of the accounts milestone against `vite preview` (not part of `npm test`; needs Chromium).
//
//   npm run e2e:accounts            (uses PLAYWRIGHT_BROWSERS_PATH if set; `npx playwright install chromium` otherwise)
//
// 1. Guest build (no Supabase env): stars work, the Sign in panel says accounts are coming soon, the built JS has no
//    Supabase code and no request ever goes to a Supabase host.
// 2. Accounts build (fake VITE_SUPABASE_URL / ANON_KEY) with the Supabase auth + REST endpoints intercepted:
//    guest stars 2 events → "send link" → magic-link callback (#access_token=…) → the account had 1 other row →
//    all 3 rows on the device and the profile, one upsert with only the device's 2 rows and only this user's id,
//    the URL keeps ?p= / ?now= and loses the tokens; sign-out keeps the saves on the device.
import { spawn, execFileSync } from 'node:child_process';
import { mkdtempSync, readdirSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const APP = join(dirname(fileURLToPath(import.meta.url)), '..');
const VITE = join(APP, 'node_modules', 'vite', 'bin', 'vite.js');
const NOW = '2026-12-12T19:00';
const FAKE_URL = 'https://fakeproj.supabase.co';
const UID = '11111111-2222-4333-8444-555555555555';
const EMAIL = 'listener@example.com';
const OTHER_ID = 'acct_only_event';

let failures = 0;
function check(cond, msg) {
  console.log(`${cond ? 'ok  ' : 'FAIL'} ${msg}`);
  if (!cond) failures++;
}

function build(outDir, env) {
  execFileSync(process.execPath, [VITE, 'build', '--outDir', outDir, '--emptyOutDir'], {
    cwd: APP,
    stdio: 'pipe',
    env: { ...process.env, BASE_PATH: '/Music-Map/', VITE_SUPABASE_URL: '', VITE_SUPABASE_ANON_KEY: '', ...env },
  });
}

async function preview(outDir, port) {
  const p = spawn(process.execPath, [VITE, 'preview', '--outDir', outDir, '--port', String(port), '--strictPort', '--bypass-lock'], { cwd: APP, stdio: 'pipe' });
  let errText = '';
  p.stderr.on('data', (d) => (errText += d));
  p.stdout.on('data', (d) => (errText += d));
  const base = `http://localhost:${port}/Music-Map/`;
  for (let i = 0; i < 100; i++) {
    try {
      if ((await fetch(base)).ok) return { p, base };
    } catch {
      /* not up yet */
    }
    await new Promise((r) => setTimeout(r, 150));
  }
  p.kill();
  throw new Error(`preview did not start: ${errText}`);
}

const b64url = (o) => Buffer.from(JSON.stringify(o)).toString('base64url');
function fakeJwt() {
  const t = Math.floor(Date.now() / 1000);
  return `${b64url({ alg: 'HS256', typ: 'JWT' })}.${b64url({ sub: UID, email: EMAIL, aud: 'authenticated', role: 'authenticated', iat: t, exp: t + 3600, session_id: 's1' })}.c2ln`;
}
const USER = { id: UID, aud: 'authenticated', role: 'authenticated', email: EMAIL, app_metadata: { provider: 'email' }, user_metadata: {}, created_at: '2026-12-01T00:00:00Z' };

async function starTwoInSearch(page, base) {
  await page.goto(`${base}?p=search&now=${NOW}`);
  const stars = page.locator('#page-search button.star[aria-pressed="false"], [data-page="search"] button.star[aria-pressed="false"]');
  let loc = stars;
  if ((await stars.count()) === 0) loc = page.locator('button.star[aria-pressed="false"]:visible');
  await loc.first().waitFor({ timeout: 15000 });
  await loc.nth(0).click();
  await loc.nth(0).click(); // the first one is now pressed, so nth(0) is the next unpressed star
  await page.waitForFunction(() => Object.keys(JSON.parse(localStorage.getItem('tunedin.saves.v1') || '{}').rows || {}).length === 2);
}

async function openSignInPanel(page) {
  // Overlays are per-session state, so after a reload in the same tab the menu may already be open.
  const item = page.locator('.menu-item', { hasText: /^Sign (in|out)$/ });
  if (!(await item.isVisible())) await page.getByRole('button', { name: /^Account menu/ }).click();
  if ((await item.getAttribute('aria-current')) !== 'true') await item.click();
}

const savedIds = (page) => page.evaluate(() => Object.keys(JSON.parse(localStorage.getItem('tunedin.saves.v1') || '{}').rows || {}).sort());

async function guestRun(browser, scratch) {
  console.log('\n# guest build (no Supabase env)');
  const out = join(scratch, 'guest');
  build(out, {});
  const js = readdirSync(join(out, 'assets')).filter((f) => f.endsWith('.js'));
  check(js.every((f) => !/supabase|gotrue|postgrest/i.test(readFileSync(join(out, 'assets', f), 'utf8'))), `no Supabase code in the guest JS (${js.join(', ')})`);
  const { p, base } = await preview(out, 4391);
  try {
    const ctx = await browser.newContext({ serviceWorkers: 'block' });
    const page = await ctx.newPage();
    const urls = [];
    page.on('request', (r) => urls.push(r.url()));
    await starTwoInSearch(page, base);
    check((await savedIds(page)).length === 2, 'guest starred 2 events');
    await page.goto(`${base}?p=profile&now=${NOW}`);
    await openSignInPanel(page);
    check(await page.getByText('Accounts are coming soon — your saves stay on this device.').isVisible(), 'Sign in panel: "Accounts are coming soon"');
    check(!urls.some((u) => /supabase/i.test(u)), 'no request to a Supabase host');
    const scripts = urls.filter((u) => u.endsWith('.js'));
    check(scripts.length > 0 && scripts.every((u) => !/supabase|\/dist-/i.test(u)), `no Supabase chunk loaded (${scripts.map((u) => u.split('/').pop()).join(', ')})`);
    await ctx.close();
  } finally {
    p.kill();
  }
}

async function accountRun(browser, scratch) {
  console.log('\n# accounts build (fake env, Supabase intercepted)');
  const out = join(scratch, 'acct');
  build(out, { VITE_SUPABASE_URL: FAKE_URL, VITE_SUPABASE_ANON_KEY: 'fake-anon-key' });
  const { p, base } = await preview(out, 4392);
  try {
    const ctx = await browser.newContext({ serviceWorkers: 'block' });
    const page = await ctx.newPage();
    const log = [];
    page.on('console', (m) => process.env.E2E_DEBUG && console.log('  [console]', m.type(), m.text()));
    page.on('pageerror', (e) => console.log('  [pageerror]', e.message));
    const cors = { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*', 'access-control-expose-headers': '*' };
    const accountRow = {
      user_id: UID,
      event_id: OTHER_ID,
      starred_at: '2026-12-05T10:00:00+00:00',
      attended: null,
      attended_set_at: null,
      prompt_state: 'pending',
      snapshot: { venue: 'Account Hall', venue_id: 'v_acct', event_name: 'Account-only show', performers: ['Somebody'], startAt: '2026-12-20T20:00', date: '2026-12-20' },
      updated_at: '2026-12-05T10:00:00+00:00',
    };
    const table = new Map([[OTHER_ID, accountRow]]);
    await ctx.route(`${FAKE_URL}/**`, async (route) => {
      const req = route.request();
      const url = new URL(req.url());
      const entry = { method: req.method(), path: url.pathname, search: url.search, auth: req.headers()['authorization'], body: req.postData() };
      if (req.method() === 'OPTIONS') return route.fulfill({ status: 204, headers: cors });
      log.push(entry);
      const json = (status, body) => route.fulfill({ status, headers: { ...cors, 'content-type': 'application/json' }, body: JSON.stringify(body) });
      if (url.pathname === '/auth/v1/otp') return json(200, {});
      if (url.pathname === '/auth/v1/user') return json(200, USER);
      if (url.pathname === '/auth/v1/logout') return json(204, {});
      if (url.pathname === '/rest/v1/user_events') {
        // A stateful fake table, as RLS would see it for this user.
        if (req.method() === 'GET') return json(200, [...table.values()]);
        if (req.method() === 'POST') {
          for (const r of JSON.parse(req.postData() || '[]')) if (r.user_id === UID) table.set(r.event_id, { ...r, updated_at: new Date().toISOString() });
          return route.fulfill({ status: 201, headers: cors, body: '' });
        }
        if (req.method() === 'DELETE') {
          const m = /event_id=in\.\(([^)]*)\)/.exec(decodeURIComponent(url.search));
          if (url.search.includes(`user_id=eq.${UID}`) && m) for (const id of m[1].split(',')) table.delete(id.replace(/"/g, ''));
          return route.fulfill({ status: 204, headers: cors, body: '' });
        }
      }
      return json(404, { message: 'not mocked' });
    });

    // Guest stars 2 events (accounts build, not signed in).
    await starTwoInSearch(page, base);
    const deviceIds = await savedIds(page);
    check(deviceIds.length === 2, `guest starred 2 events (${deviceIds.join(', ')})`);

    // Send a magic link.
    await page.goto(`${base}?p=profile&now=${NOW}`);
    await openSignInPanel(page);
    await page.getByLabel('email').fill(EMAIL);
    await page.getByRole('button', { name: 'Send link' }).click();
    await page.getByText(/Check your inbox/).waitFor({ timeout: 5000 });
    const otp = log.find((l) => l.path === '/auth/v1/otp');
    const otpBody = JSON.parse(otp?.body || '{}');
    check(otpBody.email === EMAIL, 'OTP request sent for the email');
    check(new URL(base).pathname === '/Music-Map/' && String(otp && JSON.stringify(otp)).includes(encodeURIComponent(`${base}?p=profile`)), 'magic link redirects back to the app base URL (?p=profile)');

    // The user clicks the link: tokens come back in the hash.
    const token = fakeJwt();
    await page.goto('about:blank'); // a fresh load, like the link opening a new tab (a hash-only goto would not reload)
    await page.goto(`${base}?p=profile&now=${NOW}#access_token=${token}&refresh_token=fake-refresh&expires_in=3600&expires_at=${Math.floor(Date.now() / 1000) + 3600}&token_type=bearer&type=magiclink`);
    await page
      .waitForFunction(() => Object.keys(JSON.parse(localStorage.getItem('tunedin.saves.v1') || '{}').rows || {}).length === 3, null, { timeout: 10000 })
      .catch((e) => {
        console.log('  requests:', JSON.stringify(log.map((l) => `${l.method} ${l.path}${l.search}`)));
        throw e;
      });
    await page.waitForFunction(() => !localStorage.getItem('tunedin.syncq.v1') && !!localStorage.getItem('tunedin.account.v1'), null, { timeout: 10000 });
    const after = await savedIds(page);
    check(after.length === 3 && after.includes(OTHER_ID) && deviceIds.every((id) => after.includes(id)), `after merge all 3 rows on the device (${after.join(', ')})`);

    const sel = log.find((l) => l.method === 'GET' && l.path === '/rest/v1/user_events');
    check(!!sel && sel.search.includes(`user_id=eq.${UID}`) && sel.auth === `Bearer ${token}`, 'account rows fetched for this user with the user token');
    const ups = log.filter((l) => l.method === 'POST' && l.path === '/rest/v1/user_events');
    const upRows = ups.flatMap((u) => JSON.parse(u.body));
    check(ups.length === 1, `one upsert request (got ${ups.length})`);
    check(ups.every((u) => u.search.includes('on_conflict=user_id%2Cevent_id') || u.search.includes('on_conflict=user_id,event_id')), 'upsert on_conflict=user_id,event_id');
    check(upRows.length === 2 && upRows.every((r) => deviceIds.includes(r.event_id)), `upsert carries only the 2 device rows (${upRows.map((r) => r.event_id).join(', ')})`);
    check(upRows.every((r) => r.user_id === UID), 'every upserted row has only this user’s id');
    check(ups.every((u) => u.auth === `Bearer ${token}`), 'upserts use the user token (not the anon key)');

    const loc = new URL(page.url());
    check(loc.search === `?p=profile&now=${NOW}` && loc.hash === '', `URL cleaned, routing kept (${loc.search}${loc.hash})`);
    check(await page.locator('#sec-upcoming .section-count').innerText().then((t) => t.trim() === '3').catch(() => false), 'profile Upcoming shows 3');
    check((await page.locator('button.account-btn.is-signed-in').count()) === 1, 'account button shows the signed-in state');
    await openSignInPanel(page);
    check(await page.getByText(`Signed in as ${EMAIL}`).isVisible(), 'panel: "Signed in as …"');

    // A change while signed in is pushed (debounced).
    const before = log.length;
    await page.goto(`${base}?p=search&now=${NOW}`);
    await page.locator('button.star[aria-pressed="false"]:visible').first().click();
    await page.waitForFunction(() => !localStorage.getItem('tunedin.syncq.v1'), null, { timeout: 10000 });
    const later = log.slice(before).filter((l) => l.method === 'POST' && l.path === '/rest/v1/user_events');
    check(later.length === 1 && JSON.parse(later[0].body).length === 1 && JSON.parse(later[0].body)[0].user_id === UID, 'a new star is upserted on its own');
    check(table.size === 4, `the fake account table holds the 4 rows (${table.size})`);

    // Sign out keeps the device copy.
    await page.goto(`${base}?p=profile&now=${NOW}`);
    await openSignInPanel(page);
    await page.locator('.account-panel button.btn', { hasText: 'Sign out' }).click();
    await page.getByRole('button', { name: 'Send link' }).waitFor({ timeout: 5000 });
    const kept = await savedIds(page);
    check(kept.length === 4, `after sign-out the 4 saves stay on the device (${kept.length})`);
    check(await page.evaluate(() => !localStorage.getItem('tunedin.account.v1') && !Object.keys(localStorage).some((k) => k.startsWith('sb-') && k.endsWith('-auth-token'))), 'session and sync record removed');
    await ctx.close();
  } finally {
    p.kill();
  }
}

const scratch = mkdtempSync(join(tmpdir(), 'tunedin-e2e-'));
const browser = await chromium.launch();
try {
  await guestRun(browser, scratch);
  await accountRun(browser, scratch);
} finally {
  await browser.close();
  rmSync(scratch, { recursive: true, force: true });
}
console.log(failures ? `\n${failures} check(s) failed` : '\nall checks passed');
process.exit(failures ? 1 : 0);
