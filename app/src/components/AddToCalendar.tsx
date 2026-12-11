/**
 * "Add to your calendar?" — shown after a show is starred (not when unstarring, and not for shows already under way).
 *   No  → closes.
 *   Yes → iPhone/iPad: opens the .ics, which Safari shows in the Calendar "Add Event" sheet.
 *         Android: opens Google Calendar's prefilled "new event" page (the Calendar app takes it if installed).
 *         Computer: asks which calendar (no good way to guess).
 *         Phones then show the same choices as a fallback ("Didn't open?"), with Done to close.
 * Entry contents: logic/calendar.ts.
 */
import { signal } from '@preact/signals';
import { Popup } from './Popup';
import { appData } from '../data/store';
import type { EventView } from '../logic/events';
import { buildEntry, detectPlatform, googleUrl, icsFileName, icsPath, outlookUrl, toICS, type CalendarInput } from '../logic/calendar';
import { isFuture, now } from '../logic/time';

interface Ask {
  id: string;
  /** In the dataset, so the build's static .ics exists. */
  inData: boolean;
  input: CalendarInput;
  stage: 'ask' | 'choose' | 'sent';
}

const ask = signal<Ask | null>(null);

function inputOf(v: EventView): CalendarInput {
  const venue = appData.value?.venueById.get(v.venueId);
  const sh = v.show;
  return {
    eventName: sh.name,
    venueName: v.venueName,
    venueAddress: v.venueAddress ?? venue?.address ?? null,
    venueWebsite: venue?.website ?? null,
    performers: v.performers,
    date: v.date,
    startAt: v.startAt,
    dayText: sh.day,
    timeText: sh.time,
    price: sh.price || null,
    link: sh.link,
    soldOut: v.soldOut,
  };
}

/** Call after a star is turned on. */
export function offerCalendar(v: EventView): void {
  if (!isFuture(v, now())) return;
  ask.value = { id: v.id, inData: !v.fromSnapshot && !!appData.value?.eventById.get(v.id), input: inputOf(v), stage: 'ask' };
}

const close = () => (ask.value = null);

function openIcs(a: Ask, platform: ReturnType<typeof detectPlatform>) {
  const ics = toICS(buildEntry(a.input), a.id);
  if (platform === 'ios') {
    // Safari opens a text/calendar page in the Calendar "Add Event" sheet; a blob download would only land in
    // Files. The build writes a real .ics per event; a saved show that has left the data uses a data: URL.
    window.location.href = a.inData ? `${import.meta.env.BASE_URL}${icsPath(a.id)}` : `data:text/calendar;charset=utf-8,${encodeURIComponent(ics)}`;
    return;
  }
  const url = URL.createObjectURL(new Blob([ics], { type: 'text/calendar;charset=utf-8' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = icsFileName(a.input);
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}

function openTab(href: string) {
  window.open(href, '_blank', 'noopener');
}

export function AddToCalendar() {
  const a = ask.value;
  if (!a) return null;
  const platform = detectPlatform(navigator.userAgent, navigator.maxTouchPoints);
  const entry = buildEntry(a.input);

  if (a.stage === 'ask') {
    return (
      <Popup
        open
        title="Add this show to your calendar?"
        onDismiss={close}
        actions={[
          { label: 'No', onClick: close },
          {
            label: 'Yes',
            primary: true,
            onClick: () => {
              // Opened inside the tap so the browser doesn't block it.
              if (platform === 'ios') openIcs(a, platform);
              else if (platform === 'android') openTab(googleUrl(entry));
              ask.value = { ...a, stage: platform === 'desktop' ? 'choose' : 'sent' };
            },
          },
        ]}
      >
        <p class="popup-when">{entry.title}</p>
        <p class="faint">
          {a.input.dayText} · {a.input.timeText}
        </p>
      </Popup>
    );
  }

  const choices = [
    { label: 'Google Calendar', onClick: () => (openTab(googleUrl(entry)), close()) },
    { label: platform === 'desktop' ? 'Apple, Outlook app or other (.ics)' : platform === 'ios' ? 'Apple Calendar' : 'Other calendar app (.ics)', onClick: () => (openIcs(a, platform), close()) },
    { label: 'Outlook.com', onClick: () => (openTab(outlookUrl(entry)), close()) },
  ];
  // Put the one already tried last on phones.
  if (a.stage === 'sent' && platform === 'android') choices.push(choices.shift()!);
  if (a.stage === 'sent' && platform === 'ios') choices.push(choices.splice(1, 1)[0]);

  return (
    <Popup
      open
      title={a.stage === 'choose' ? 'Which calendar?' : 'Opening your calendar…'}
      onDismiss={close}
      stacked
      actions={[...choices, { label: a.stage === 'choose' ? 'Cancel' : 'Done', onClick: close, primary: a.stage === 'sent' }]}
    >
      <p class="faint">{a.stage === 'choose' ? entry.title : "Didn't open, or use a different calendar? Pick one:"}</p>
    </Popup>
  );
}
