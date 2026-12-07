/**
 * "Did you go?" — on app open (any page), asks about each starred event whose night is over and whose attended
 * mark is still unset, one popup after another (rules in logic/prompt.ts). Each event is shown at most once per
 * app open (session `promptsShown`); "Ask me later" re-asks on the next open on a later day.
 */
import { useEffect, useState } from 'preact/hooks';
import { Popup } from './Popup';
import { saves, answerPrompt, readPromptBook } from '../state/saves';
import { session, updatePage } from '../state/session';
import { duePrompts, promptQuestion } from '../logic/prompt';
import { formatStart, now } from '../logic/time';

export function DidYouGo() {
  const [queue, setQueue] = useState<string[]>([]);

  useEffect(() => {
    const due = duePrompts(saves.value, { at: now(), shown: session.value.profile.promptsShown, laterOn: readPromptBook().laterOn });
    setQueue(due.map((r) => r.event_id));
  }, []);

  const id = queue[0];
  const row = id ? saves.value[id] : undefined;

  // Record it as shown this app open as soon as it is on screen.
  useEffect(() => {
    if (!id) return;
    const shown = session.value.profile.promptsShown;
    if (!shown.includes(id)) updatePage('profile', { promptsShown: [...shown, id] });
    if (!row) setQueue((q) => q.slice(1)); // unstarred / removed meanwhile
  }, [id]);

  if (!row) return null;
  const answer = (a: 'yes' | 'no' | 'later') => {
    answerPrompt(row.event_id, a);
    setQueue((q) => q.slice(1));
  };
  return (
    <Popup
      key={row.event_id}
      open
      title={promptQuestion(row)}
      actions={[
        { label: 'Yes', onClick: () => answer('yes'), primary: true },
        { label: 'No', onClick: () => answer('no') },
        { label: 'Ask me later', onClick: () => answer('later') },
      ]}
    >
      <p class="popup-when">
        {formatStart(row.snapshot)}
        {queue.length > 1 && <span class="faint"> · {queue.length - 1} more after this</span>}
      </p>
    </Popup>
  );
}
