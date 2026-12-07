import './overlays.css';

interface StarProps {
  on: boolean;
  onToggle: (on: boolean) => void;
  /** What is being saved, for the accessible label, e.g. "Mdou Moctar at Bowery Ballroom". */
  label?: string;
  size?: number;
}

/** Save toggle. 44 px tap target; coral and filled when saved. */
export function Star({ on, onToggle, label, size = 20 }: StarProps) {
  return (
    <button
      class="icon-btn star"
      aria-pressed={on}
      aria-label={label ? `Save ${label}` : 'Save event'}
      onClick={(e) => {
        e.stopPropagation();
        onToggle(!on);
      }}
    >
      <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M12 3.2l2.6 5.5 6 .8-4.4 4.1 1.1 5.9L12 16.6l-5.3 2.9 1.1-5.9-4.4-4.1 6-.8z"
          fill={on ? 'currentColor' : 'none'}
          stroke="currentColor"
          stroke-width="1.5"
          stroke-linejoin="round"
        />
      </svg>
    </button>
  );
}
