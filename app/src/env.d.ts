/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Supabase Project URL; empty / unset = guest-only build. */
  readonly VITE_SUPABASE_URL?: string;
  /** Supabase anon (public) key; public by design, protected by row-level security. */
  readonly VITE_SUPABASE_ANON_KEY?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
