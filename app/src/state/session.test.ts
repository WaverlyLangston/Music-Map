import { describe, expect, it } from 'vitest';
import { defaultSession, readSession, writeSession, STORAGE_KEY } from './session';

class MemStorage {
  m = new Map<string, string>();
  get length() {
    return this.m.size;
  }
  clear() {
    this.m.clear();
  }
  getItem(k: string) {
    return this.m.get(k) ?? null;
  }
  key(i: number) {
    return [...this.m.keys()][i] ?? null;
  }
  removeItem(k: string) {
    this.m.delete(k);
  }
  setItem(k: string, v: string) {
    this.m.set(k, v);
  }
}

describe('session store', () => {
  it('starts at defaults (map page, nothing open)', () => {
    const s = readSession(new MemStorage() as Storage);
    expect(s).toEqual(defaultSession());
    expect(s.page).toBe('map');
  });

  it('round-trips through storage', () => {
    const store = new MemStorage() as Storage;
    const s = defaultSession();
    s.page = 'search';
    s.search.text = 'jazz';
    s.search.filters.saved = true;
    s.scroll.search = 420;
    s.layers.profile = [{ kind: 'subpage', id: 'upcoming' }];
    writeSession(s, store);
    expect(readSession(store)).toEqual(s);
  });

  it('fills missing fields from defaults and ignores junk', () => {
    const store = new MemStorage() as Storage;
    store.setItem(STORAGE_KEY, JSON.stringify({ v: 1, page: 'nowhere', search: { text: 'x' } }));
    const s = readSession(store);
    expect(s.page).toBe('map');
    expect(s.search.text).toBe('x');
    expect(s.search.filters).toEqual(defaultSession().search.filters);
    store.setItem(STORAGE_KEY, '{not json');
    expect(readSession(store)).toEqual(defaultSession());
  });

  it('works without storage', () => {
    expect(readSession(null)).toEqual(defaultSession());
    expect(() => writeSession(defaultSession(), null)).not.toThrow();
  });
});
