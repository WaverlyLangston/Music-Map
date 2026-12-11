import type { ComponentChildren } from 'preact';
import { useRef } from 'preact/hooks';
import { useFocusTrap } from './focus';
import './overlays.css';

export interface PopupAction {
  label: string;
  onClick: () => void;
  primary?: boolean;
}

interface PopupProps {
  open: boolean;
  title: string;
  children?: ComponentChildren;
  actions: PopupAction[];
  /** ESC / tapping outside. Omit to require an explicit choice. */
  onDismiss?: () => void;
  /** One full-width button per line (for longer choices). */
  stacked?: boolean;
}

/** Small centred modal with a few choices (e.g. "Did you go to … at …?" — Yes / No / Ask me later). */
export function Popup({ open, title, children, actions, onDismiss, stacked }: PopupProps) {
  const ref = useRef<HTMLDivElement>(null);
  useFocusTrap(ref, open, onDismiss);
  if (!open) return null;
  return (
    <div class="popup-wrap" onClick={(e) => e.target === e.currentTarget && onDismiss?.()}>
      <div ref={ref} class="popup card" role="alertdialog" aria-modal="true" aria-labelledby="popup-title" tabIndex={-1}>
        <h2 id="popup-title" class="name">
          {title}
        </h2>
        {children && <div class="popup-body">{children}</div>}
        <div class={`popup-actions${stacked ? ' stacked' : ''}`}>
          {actions.map((a) => (
            <button key={a.label} class={`btn${a.primary ? ' primary' : ''}`} onClick={a.onClick}>
              {a.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
