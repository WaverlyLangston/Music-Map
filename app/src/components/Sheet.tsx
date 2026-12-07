import type { ComponentChildren } from 'preact';
import { useRef, useState } from 'preact/hooks';
import { useFocusTrap } from './focus';
import './sheet.css';

interface SheetProps {
  open: boolean;
  /** Full height (dragged up) vs half height. */
  full?: boolean;
  onFullChange?: (full: boolean) => void;
  onClose: () => void;
  /** Accessible name; usually the venue / event name shown in the header. */
  label: string;
  header?: ComponentChildren;
  children: ComponentChildren;
  /** Scroll position key, so the sheet body restores its scroll. */
  onScroll?: (y: number) => void;
}

const CLOSE_PX = 90; // drag down this far from half height to close
const SNAP_PX = 60; // drag this far to switch between half and full

/**
 * Bottom sheet: opens at half height, drag the handle/header up for full height, down to go back to half or
 * close. ESC and the back gesture close it (the page wires `onClose` to the history layer). Focus stays inside
 * while it is open. Positioned inside its page, above the nav bar.
 */
export function Sheet({ open, full = false, onFullChange, onClose, label, header, children, onScroll }: SheetProps) {
  const ref = useRef<HTMLDivElement>(null);
  const drag = useRef<{ y0: number; dy: number; id: number } | null>(null);
  const [dy, setDy] = useState(0);
  useFocusTrap(ref, open, onClose);

  const onDown = (e: PointerEvent) => {
    if ((e.target as HTMLElement).closest('button, a, input')) return;
    drag.current = { y0: e.clientY, dy: 0, id: e.pointerId };
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
  };
  const onMove = (e: PointerEvent) => {
    const d = drag.current;
    if (!d || d.id !== e.pointerId) return;
    d.dy = e.clientY - d.y0;
    setDy(d.dy);
  };
  const onUp = () => {
    const d = drag.current;
    drag.current = null;
    setDy(0);
    if (!d) return;
    if (d.dy < -SNAP_PX && !full) onFullChange?.(true);
    else if (d.dy > SNAP_PX && full) onFullChange?.(false);
    else if (d.dy > CLOSE_PX && !full) onClose();
  };
  const onKeyHandle = (e: KeyboardEvent) => {
    if (e.key === 'ArrowUp' || e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onFullChange?.(!full);
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (full) onFullChange?.(false);
      else onClose();
    }
  };

  if (!open) return null;
  const dragging = drag.current !== null;
  return (
    <div
      ref={ref}
      class={`sheet card${full ? ' is-full' : ''}${dragging ? ' is-dragging' : ''}`}
      role="dialog"
      aria-modal="true"
      aria-label={label}
      tabIndex={-1}
      style={dy ? { height: `max(72px, calc(${full ? 'var(--sheet-full)' : 'var(--sheet-half)'} - ${dy}px))` } : undefined}
    >
      <div class="sheet-grab" onPointerDown={onDown} onPointerMove={onMove} onPointerUp={onUp} onPointerCancel={onUp}>
        <button
          class="sheet-handle"
          aria-label={full ? 'Shrink to half height' : 'Expand to full height'}
          onClick={() => onFullChange?.(!full)}
          onKeyDown={onKeyHandle}
        >
          <span />
        </button>
        <div class="sheet-head">
          <div class="sheet-title">{header ?? <h2 class="name">{label}</h2>}</div>
          <button class="icon-btn sheet-close" aria-label="Close" onClick={onClose}>
            <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
              <path d="M4 4l10 10M14 4L4 14" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
            </svg>
          </button>
        </div>
      </div>
      <div class="sheet-body" onScroll={onScroll ? (e) => onScroll((e.currentTarget as HTMLElement).scrollTop) : undefined}>
        {children}
      </div>
    </div>
  );
}
