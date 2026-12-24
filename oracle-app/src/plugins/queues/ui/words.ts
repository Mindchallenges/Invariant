import type { Since } from "../entities/since";

/** The words of this feature's own controls. What is said of a line, a stop, a
 * card or a count is the engine's. */
export const WORDS = {
  tab: "Lines",
  title: "One line",
  calls: "Your calls",
  reading: "Reading the lines.",
  lineOf: (name: string) => `${name}’s line`,
  now: "Now",
  nowOn: (name: string) => `Now, on ${name}’s line`,
  empty: "No task stands on this line yet.",
  none: "No project is registered on this Mac yet. On the Mac, set up the first one in its own folder.",

  /** Under a count at an end. */
  end: { more: "show more", loading: "one moment", stuck: "not read, try again" },
  earlier: (tasks: number) => `${tasks} earlier`,
  added: {
    past: (tasks: number) => (tasks === 1 ? "1 earlier task added" : `${tasks} earlier tasks added`),
    next: (tasks: number) => (tasks === 1 ? "1 later task added" : `${tasks} later tasks added`),
  },
  atOnce: (tasks: number) => `${tasks} tasks at once`,

  all: "All lines",
  settings: "Settings",

  stop: "A task",
  readingStop: "Reading it.",
  /** What a field asks, by the name the engine has for it. */
  notes: { reason: { label: "Why is it done?", hint: "One sentence. It is kept with the task." } },
  note: { label: "Say why", hint: "One sentence." },
  goOn: "Go on",
  elsewhere: "Look at it on the Mac.",
} as const;

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"] as const;

/** The same words as the engine's on a stop. */
export function wordsOfSince(since: Since): string {
  if (since.on === "yesterday") return "Since yesterday";
  if (since.on !== "day") return `Since this ${since.on}`;
  const { date, isThisYear } = since;
  return `Since ${date.getDate()} ${MONTHS[date.getMonth()]}${isThisYear ? "" : ` ${date.getFullYear()}`}`;
}

export const wordsOfNote = (name: string): { readonly label: string; readonly hint: string } =>
  name === "reason" ? WORDS.notes.reason : WORDS.note;
