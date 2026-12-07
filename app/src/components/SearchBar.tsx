import './shell.css';

interface SearchBarProps {
  value: string;
  onInput: (v: string) => void;
  onSubmit: (v: string) => void;
  /** Accessible label, e.g. "Search venues or addresses". */
  label: string;
  placeholder?: string;
  class?: string;
}

/**
 * The floating search field: faint "search" placeholder, magnifier inside the right end that submits, and
 * enterkeyhint="search" so phone keyboards show a search key. Used on the map and the search page.
 */
export function SearchBar({ value, onInput, onSubmit, label, placeholder = 'search', class: cls = '' }: SearchBarProps) {
  return (
    <form
      class={`searchbar card ${cls}`}
      role="search"
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit(value);
      }}
    >
      <input
        type="search"
        aria-label={label}
        placeholder={placeholder}
        enterkeyhint="search"
        autocomplete="off"
        autocapitalize="off"
        spellcheck={false}
        value={value}
        onInput={(e) => onInput((e.currentTarget as HTMLInputElement).value)}
      />
      <button type="submit" class="searchbar-go" aria-label="Submit search">
        <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8">
          <circle cx="10.5" cy="10.5" r="6" />
          <path d="M15 15l5 5" stroke-linecap="round" />
        </svg>
      </button>
    </form>
  );
}
