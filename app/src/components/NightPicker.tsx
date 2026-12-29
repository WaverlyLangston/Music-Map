import { useRef } from 'preact/hooks';
import { formatDate } from '../logic/time';

interface NightPickerProps {
  /** The night shown; null = tonight. */
  night: string | null;
  today: string;
  /** Last date with data. */
  last: string;
  onPick: (date: string | null) => void;
  onStep: (days: number) => void;
}

const Arrow = ({ d }: { d: string }) => (
  <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6">
    <path d={d} stroke-linecap="round" stroke-linejoin="round" />
  </svg>
);

/** The map's date control under the search bar: a day back, the night shown (opens the date picker), a day on.
 * It stays in the middle on every night, so a second quick tap on an arrow lands on the arrow; "back to tonight" comes up
 * at its right (Waverly, 2026-12-29). */
export function NightPicker({ night, today, last, onPick, onStep }: NightPickerProps) {
  const input = useRef<HTMLInputElement>(null);
  const shown = night ?? today;
  return (
    <div class="night-row">
      <div class="night card" role="group" aria-label="Night shown on the map">
        <button type="button" class="icon-btn" aria-label="Previous night" disabled={!night} onClick={() => onStep(-1)}>
          <Arrow d="M10 3L5 8l5 5" />
        </button>
        <label class={`night-date${night ? ' is-set' : ''}`}>
          <span aria-hidden="true">{night ? formatDate(night) : 'tonight'}</span>
          <input
            ref={input}
            type="date"
            aria-label="Choose a night"
            min={today}
            max={last}
            value={shown}
            onClick={() => {
              try { input.current?.showPicker?.(); } catch { /* the browser opens it itself */ }
            }}
            onChange={(e) => {
              const v = (e.currentTarget as HTMLInputElement).value;
              if (v && v <= last) onPick(v);
            }}
          />
        </label>
        <button type="button" class="icon-btn" aria-label="Next night" disabled={shown >= last} onClick={() => onStep(1)}>
          <Arrow d="M6 3l5 5-5 5" />
        </button>
      </div>
      {night && (
        <button type="button" class="night-tonight card" onClick={() => onPick(null)}>
          back to tonight
        </button>
      )}
    </div>
  );
}
