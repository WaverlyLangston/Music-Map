import type { ComponentChildren } from 'preact';
import { useLayoutEffect, useRef } from 'preact/hooks';
import { getScroll, setScroll } from '../state/session';
import { useFocusTrap } from './focus';
import './shell.css';

interface SubpageProps {
  title: string;
  onBack: () => void;
  /** Session scroll key, e.g. 'profile/history'. */
  scrollKey: string;
  children: ComponentChildren;
}

/** Full-page list inside a page (e.g. full history), with a back button at the top left. Owns a history entry. */
export function Subpage({ title, onBack, scrollKey, children }: SubpageProps) {
  const ref = useRef<HTMLDivElement>(null);
  const body = useRef<HTMLDivElement>(null);
  useFocusTrap(ref, true, onBack);
  useLayoutEffect(() => {
    if (body.current) body.current.scrollTop = getScroll(scrollKey);
  }, []);
  return (
    <div ref={ref} class="subpage" role="region" aria-label={title} tabIndex={-1}>
      <header class="subpage-head">
        <button class="icon-btn" aria-label="Back" onClick={onBack}>
          <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7">
            <path d="M15 5l-7 7 7 7" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </button>
        <h2 class="name">{title}</h2>
      </header>
      <div ref={body} class="subpage-body" onScroll={(e) => setScroll(scrollKey, (e.currentTarget as HTMLElement).scrollTop)}>
        {children}
      </div>
    </div>
  );
}
