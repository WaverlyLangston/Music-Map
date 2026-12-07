import type { ComponentChildren } from 'preact';
import { useRef } from 'preact/hooks';
import { useFocusTrap } from './focus';
import './overlays.css';

interface SidePanelProps {
  open: boolean;
  onClose: () => void;
  label: string;
  /** CSS width. Account menu: the right sixth with a minimum; second panel: about half, wider on phones. */
  width?: string;
  /** Stacking level: 0 = first panel, 1 = second panel pushed out beside it. */
  level?: number;
  /** Offset from the right edge (the second panel sits left of the first). */
  right?: string;
  /** Draw the dimming scrim behind (only the bottom-most panel draws it). */
  scrim?: boolean;
  children: ComponentChildren;
}

export const MENU_WIDTH = 'max(16.667vw, 220px)';
// about half the page on phones and tablets (wider as needed to stay readable); capped near phone width on desktop
export const SECOND_WIDTH = 'min(calc(100vw - 48px), max(min(50vw, 440px), 320px))';

/** Panel sliding in from the right edge, for the account menu and its second panel. */
export function SidePanel({ open, onClose, label, width = MENU_WIDTH, level = 0, right = '0px', scrim = true, children }: SidePanelProps) {
  const ref = useRef<HTMLDivElement>(null);
  useFocusTrap(ref, open, onClose);
  if (!open) return null;
  return (
    <>
      {scrim && <div class="scrim" onClick={onClose} aria-hidden="true" />}
      <div
        ref={ref}
        class="side-panel"
        role="dialog"
        aria-modal="true"
        aria-label={label}
        tabIndex={-1}
        style={{ width, right, zIndex: 41 + level }}
      >
        {children}
      </div>
    </>
  );
}
