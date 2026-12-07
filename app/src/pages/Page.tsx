import type { ComponentChildren } from 'preact';
import { useEffect, useLayoutEffect, useRef } from 'preact/hooks';
import { getScroll, setScroll, type PageId } from '../state/session';

/**
 * A page container. All three pages stay mounted (hidden ones are invisible and inert), so their DOM, inputs and
 * scroll survive tab switches; the scroll offset is also saved to the session so it is restored after a reload —
 * including when the content arrives later (data still loading), until the user scrolls themselves.
 */
export function Page({ id, visible, label, children, class: cls = '' }: { id: PageId; visible: boolean; label: string; children: ComponentChildren; class?: string }) {
  const ref = useRef<HTMLElement>(null);
  const inner = useRef<HTMLDivElement>(null);
  const frame = useRef(0);
  const pending = useRef<number | null>(null);

  const tryRestore = () => {
    const el = ref.current;
    const target = pending.current;
    if (!el || target === null) return;
    el.scrollTop = target;
    if (Math.abs(el.scrollTop - target) <= 1) pending.current = null;
  };

  useLayoutEffect(() => {
    if (!visible) return;
    pending.current = getScroll(id) || null;
    tryRestore();
  }, [visible]);

  useEffect(() => {
    const el = inner.current;
    if (!el || typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(() => tryRestore());
    ro.observe(el);
    const cancel = () => (pending.current = null);
    ref.current?.addEventListener('wheel', cancel, { passive: true });
    ref.current?.addEventListener('touchstart', cancel, { passive: true });
    return () => ro.disconnect();
  }, []);

  return (
    <section
      ref={ref}
      id={`page-${id}`}
      class={`page page-${id} ${cls}`}
      hidden={!visible}
      aria-label={label}
      {...(!visible ? { inert: true } : {})}
      onScroll={(e) => {
        if (pending.current !== null) return; // restoring: don't overwrite the saved offset
        const el = e.currentTarget as HTMLElement;
        cancelAnimationFrame(frame.current);
        frame.current = requestAnimationFrame(() => setScroll(id, el.scrollTop));
      }}
    >
      <div ref={inner} class="page-inner">
        {children}
      </div>
    </section>
  );
}
