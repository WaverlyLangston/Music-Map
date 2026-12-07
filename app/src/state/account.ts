/**
 * Accounts (Supabase Auth, email magic link) and account sync of the saves.
 *
 * Off unless the build has VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY: then ACCOUNTS_ENABLED is a compile-time
 * false, the dynamic import of @supabase/supabase-js is dead code and guest builds carry no Supabase chunk at all.
 *
 * Flow:
 * - captureAuthCallback() runs before initHistory(): it takes the magic-link tokens (#access_token=… or an
 *   #error=…) out of the URL, keeping `?p=` / `?now=` and history.state, so the router never sees them.
 * - initAccount() loads supabase-js, restores a stored session or installs the captured one (setSession), and
 *   starts the SyncEngine (sync.ts) for the signed-in user: first sign-in on this device merges device + account.
 * - Sign-out: pending changes get a short last chance to push; the session and sync bookkeeping are cleared from
 *   this device, and the saves stay on the device as guest data (nothing is deleted).
 */
import { signal } from '@preact/signals';
import type { SupabaseClient, Session } from '@supabase/supabase-js';
import { saves, replaceSaves, type SaveRows } from './saves';
import { SyncEngine, clearSyncRecords, type DbClient, type SyncStatus } from './sync';
import { showToast } from '../components/Toast';

const SUPABASE_URL = (import.meta.env.VITE_SUPABASE_URL ?? '') as string;
const SUPABASE_KEY = (import.meta.env.VITE_SUPABASE_ANON_KEY ?? '') as string;
export const ACCOUNTS_ENABLED: boolean = !!(import.meta.env.VITE_SUPABASE_URL && import.meta.env.VITE_SUPABASE_ANON_KEY);

export type AccountStatus = 'disabled' | 'loading' | 'guest' | 'signed-in';
export interface AccountState {
  status: AccountStatus;
  email: string | null;
  uid: string | null;
}

export const account = signal<AccountState>({ status: ACCOUNTS_ENABLED ? 'loading' : 'disabled', email: null, uid: null });
export const syncStatus = signal<SyncStatus>('idle');

function local(): Storage | null {
  try {
    return typeof localStorage !== 'undefined' ? localStorage : null;
  } catch {
    return null;
  }
}

// ---------------------------------------------------------------------------------------------------------------
// Auth callback in the URL

interface Captured {
  access_token?: string;
  refresh_token?: string;
  error?: string;
  error_code?: string;
  error_description?: string;
}
let captured: Captured | null = null;

const AUTH_PARAMS = ['access_token', 'refresh_token', 'expires_in', 'expires_at', 'token_type', 'type', 'provider_token', 'provider_refresh_token', 'error', 'error_code', 'error_description', 'code', 'sb'];

/**
 * Pull magic-link tokens / errors out of the URL (hash and query), then clean the URL in place.
 * Call before initHistory(). Returns true when something was captured.
 */
export function captureAuthCallback(): boolean {
  if (!ACCOUNTS_ENABLED || typeof location === 'undefined') return false;
  const hash = new URLSearchParams(location.hash.replace(/^#/, ''));
  const query = new URLSearchParams(location.search);
  const get = (k: string) => hash.get(k) ?? query.get(k) ?? undefined;
  if (!get('access_token') && !get('error') && !get('error_description')) return false;
  captured = {
    access_token: get('access_token'),
    refresh_token: get('refresh_token'),
    error: get('error'),
    error_code: get('error_code'),
    error_description: get('error_description'),
  };
  // Keep every other query parameter exactly as written (e.g. ?now=2026-12-12T19:00 without %3A).
  const rest = location.search
    .replace(/^\?/, '')
    .split('&')
    .filter((kv) => kv && !AUTH_PARAMS.includes(decodeURIComponent(kv.split('=')[0])));
  history.replaceState(history.state, '', location.pathname + (rest.length ? `?${rest.join('&')}` : ''));
  return true;
}

/** Where the magic link sends people back to: the app's base URL, on the Profile tab. */
export function redirectUrl(): string {
  return new URL(`${import.meta.env.BASE_URL}?p=profile`, location.href).href;
}

// ---------------------------------------------------------------------------------------------------------------
// Client

let clientP: Promise<SupabaseClient> | null = null;

function getClient(): Promise<SupabaseClient> {
  if (!ACCOUNTS_ENABLED) return Promise.reject(new Error('accounts are not configured'));
  clientP ??= import('@supabase/supabase-js').then(({ createClient }) =>
    createClient(SUPABASE_URL, SUPABASE_KEY, {
      auth: {
        // Tokens are taken from the URL by captureAuthCallback() (the router rewrites the URL first).
        detectSessionInUrl: false,
        // Implicit flow: the link works even when opened in another browser than the one that asked for it.
        flowType: 'implicit',
        persistSession: true,
        autoRefreshToken: true,
      },
    }),
  );
  return clientP;
}

// ---------------------------------------------------------------------------------------------------------------
// Sync wiring

let engine: SyncEngine | null = null;
let engineUid: string | null = null;

function startSync(client: SupabaseClient, uid: string): void {
  if (engine && engineUid === uid) return;
  engine?.stop();
  engineUid = uid;
  engine = new SyncEngine({
    db: client as unknown as DbClient,
    uid,
    store: local(),
    getRows: () => saves.value,
    setRows: (rows: SaveRows) => replaceSaves(rows),
    subscribe: (cb) => {
      let prev = saves.value;
      return saves.subscribe((next) => {
        const p = prev;
        prev = next;
        if (p !== next) cb(p, next);
      });
    },
    onStatus: (s) => (syncStatus.value = s),
    onError: (kind) =>
      showToast(
        kind === 'start'
          ? "Couldn't reach your account — your saves are safe on this device and will sync when you're back online."
          : "Couldn't sync just now — your saves are safe on this device. Retrying…",
        4500,
      ),
    isOnline: () => (typeof navigator === 'undefined' ? true : navigator.onLine !== false),
    events: typeof window !== 'undefined' ? window : null,
  });
  void engine.start();
}

function stopSync(): void {
  engine?.stop();
  engine = null;
  engineUid = null;
  syncStatus.value = 'idle';
}

function applySession(client: SupabaseClient, s: Session | null): void {
  if (s?.user) {
    account.value = { status: 'signed-in', email: s.user.email ?? null, uid: s.user.id };
    startSync(client, s.user.id);
  } else {
    stopSync();
    account.value = { status: 'guest', email: null, uid: null };
  }
}

function linkErrorText(c: Captured): string {
  const code = `${c.error_code ?? ''} ${c.error_description ?? ''}`.toLowerCase();
  if (code.includes('expired') || code.includes('invalid')) return 'That sign-in link has expired or was already used — send a new one.';
  return "That sign-in link didn't work — send a new one.";
}

let inited = false;

/** Load Supabase and restore / complete sign-in. Safe to call more than once; a no-op when not configured. */
export async function initAccount(): Promise<void> {
  if (!ACCOUNTS_ENABLED || inited) return;
  inited = true;
  let client: SupabaseClient;
  try {
    client = await getClient();
  } catch {
    account.value = { status: 'guest', email: null, uid: null };
    showToast("Accounts couldn't load — your saves stay on this device.", 4000);
    return;
  }
  const c = captured;
  captured = null;
  if (c?.access_token && c.refresh_token) {
    const { error } = await client.auth.setSession({ access_token: c.access_token, refresh_token: c.refresh_token });
    if (error) showToast(linkErrorText({ error_description: error.message }), 4500);
    else showToast('Signed in — your saves now sync to your account.');
  } else if (c?.error || c?.error_description) {
    showToast(linkErrorText(c), 4500);
  }
  const { data } = await client.auth.getSession();
  applySession(client, data.session);
  client.auth.onAuthStateChange((event, s) => {
    // Never await Supabase calls inside this callback (supabase-js holds a lock while it runs).
    if (event === 'TOKEN_REFRESHED' || event === 'USER_UPDATED') {
      if (s?.user) account.value = { status: 'signed-in', email: s.user.email ?? null, uid: s.user.id };
      return;
    }
    setTimeout(() => applySession(client, s), 0);
  });
}

export type SendResult = { ok: true } | { ok: false; message: string };

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Email a magic link. */
export async function sendMagicLink(email: string): Promise<SendResult> {
  const addr = email.trim();
  if (!EMAIL_RE.test(addr)) return { ok: false, message: 'Enter a valid email address.' };
  try {
    const client = await getClient();
    const { error } = await client.auth.signInWithOtp({ email: addr, options: { emailRedirectTo: redirectUrl(), shouldCreateUser: true } });
    if (!error) return { ok: true };
    const m = error.message.toLowerCase();
    if (m.includes('rate') || (error as { status?: number }).status === 429)
      return { ok: false, message: 'Too many links sent — wait a minute and try again.' };
    return { ok: false, message: "Couldn't send the link — check the address and try again." };
  } catch {
    return { ok: false, message: "Couldn't reach the sign-in service — check your connection and try again." };
  }
}

/** Sign out on this device. Saves stay on the device as guest data. */
export async function signOut(): Promise<void> {
  const client = await getClient().catch(() => null);
  const e = engine;
  if (e) await Promise.race([e.flush(), new Promise((r) => setTimeout(r, 3000))]);
  stopSync();
  clearSyncRecords(local());
  try {
    await client?.auth.signOut({ scope: 'local' });
  } catch {
    /* the local session is removed either way */
  }
  account.value = { status: 'guest', email: null, uid: null };
  showToast('Signed out — your saves stay on this device.');
}
