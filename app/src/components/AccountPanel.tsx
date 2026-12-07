import { useState } from 'preact/hooks';
import { account, syncStatus, sendMagicLink, signOut, ACCOUNTS_ENABLED } from '../state/account';
import { saves } from '../state/saves';

type Phase = { k: 'idle' } | { k: 'sending' } | { k: 'sent'; email: string } | { k: 'error'; message: string };

const SYNC_TEXT = {
  idle: 'Your saves sync to your account.',
  syncing: 'Syncing…',
  offline: "Offline — changes will sync when you're back online.",
  error: "Couldn't sync — retrying. Your saves are safe on this device.",
} as const;

/** Sign in / Sign out panel of the account menu. */
export function AccountPanel() {
  const [email, setEmail] = useState('');
  const [phase, setPhase] = useState<Phase>({ k: 'idle' });
  const [busy, setBusy] = useState(false);
  const count = Object.keys(saves.value).length;
  const onDevice = (
    <span class="faint">
      {count} saved {count === 1 ? 'show' : 'shows'} on this device.
    </span>
  );

  if (!ACCOUNTS_ENABLED)
    return (
      <p class="dim">
        Accounts are coming soon — your saves stay on this device.
        <br />
        {onDevice}
      </p>
    );

  const a = account.value;
  if (a.status === 'loading') return <p class="faint">Checking your account…</p>;

  if (a.status === 'signed-in')
    return (
      <div class="account-panel">
        <p class="dim">
          Signed in as <strong class="account-email">{a.email ?? 'your account'}</strong>
        </p>
        <p class="faint" role="status">
          {SYNC_TEXT[syncStatus.value]}
        </p>
        <button
          class="btn"
          disabled={busy}
          onClick={async () => {
            setBusy(true);
            await signOut();
            setBusy(false);
            setPhase({ k: 'idle' });
          }}
        >
          {busy ? 'Signing out…' : 'Sign out'}
        </button>
        <p class="faint">Signing out keeps your saves on this device.</p>
      </div>
    );

  if (phase.k === 'sent')
    return (
      <div class="account-panel">
        <p class="dim" role="status">
          Check your inbox — we sent a sign-in link to <strong class="account-email">{phase.email}</strong>. Open it on this device to sign in.
        </p>
        <button class="btn" onClick={() => setPhase({ k: 'idle' })}>
          Use a different email
        </button>
      </div>
    );

  const submit = async (e: Event) => {
    e.preventDefault();
    setPhase({ k: 'sending' });
    const r = await sendMagicLink(email);
    setPhase(r.ok ? { k: 'sent', email: email.trim() } : { k: 'error', message: r.message });
  };

  return (
    <form class="account-panel" onSubmit={submit} noValidate>
      <p class="dim">Sign in with an email link — no password. Your saves on this device join your account.</p>
      <label class="filter-field account-field">
        email
        <input
          type="email"
          name="email"
          autocomplete="email"
          inputMode="email"
          required
          placeholder="you@example.com"
          value={email}
          onInput={(e) => setEmail((e.target as HTMLInputElement).value)}
          aria-invalid={phase.k === 'error' ? 'true' : undefined}
          aria-describedby={phase.k === 'error' ? 'account-error' : undefined}
        />
      </label>
      {phase.k === 'error' && (
        <p id="account-error" class="account-error" role="alert">
          {phase.message}
        </p>
      )}
      <button class="btn primary" type="submit" disabled={phase.k === 'sending'}>
        {phase.k === 'sending' ? 'Sending…' : 'Send link'}
      </button>
      <p>{onDevice}</p>
    </form>
  );
}
