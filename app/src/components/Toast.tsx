import { signal } from '@preact/signals';
import './overlays.css';

interface ToastItem {
  id: number;
  text: string;
}

const toasts = signal<ToastItem[]>([]);
let seq = 0;

/** Show a short message above the nav bar (e.g. "Saved", "No NYC address found"). */
export function showToast(text: string, ms = 2800): void {
  const id = ++seq;
  toasts.value = [...toasts.value, { id, text }];
  setTimeout(() => {
    toasts.value = toasts.value.filter((t) => t.id !== id);
  }, ms);
}

/** Mount once near the app root. */
export function ToastHost() {
  return (
    <div class="toast-host" role="status" aria-live="polite">
      {toasts.value.map((t) => (
        <div key={t.id} class="toast card">
          {t.text}
        </div>
      ))}
    </div>
  );
}
