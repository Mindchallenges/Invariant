import { type WhyNotDone, wordsOfNotSigned, wordsOfProblem } from "../../../sdk";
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
  openTask: "Open the task",
  elsewhere: "Look at it on the Mac.",

  suggestion: {
    title: "Suggestions",
    text: "What it is to do",
    putOff: "Put it off",
    dismiss: "Dismiss",
    stays: "It stays a suggestion",
    until: "Put it off until when?",
    meanwhile:
      "Until then it is not counted on the first screen and nobody reminds you. It stands in the list under “put off”, and you can bring it back or take it at any time.",
    others: "What becomes of those that wait for it?",
  },

  budget: {
    title: "This week’s budget",
    reading: "Reading…",
    used: "of what your plan gives you in a week is used.",
    stopsHere: (stops: string) => `the lines stop here, ${stops}`,
    meter: (share: string, stops: string) => `${share} used, the lines stop at ${stops}`,
    limit: "The lines may use",
    everyProject: "On this Mac, for every project.",
    atTheMac: "It is changed at the Mac.",
    lock: "Asks for your passkey when it gets looser.",
    hours: "In the last 5 hours",
    /** Before how long ago it was. */
    read: "Read",
  },

  adding: {
    over: "New task",
    title: "Add a task",
    field: "What should be done?",
    change: "Tap a word to change it.",
    put: "Put it on the line",
    wait: "One moment",
    /** The Mac's own sentence, for words that are too long to be sent to it. */
    tooLong: (most: number) => `These words are too long: ${most} letters is the most. Shorten them.`,
    atTheMac: "Run this line at the Mac:",
    /** What stands between the underlined words of the one sentence. */
    joints: { in: "In ", place: ", ", route: ", as ", model: ", with ", effort: " at ", end: "." },
    /** A place as its word, and what follows it in the sentence. */
    places: {
      next: { word: () => "next", then: " on the line" },
      end: { word: () => "at the end", then: " of the line" },
      after: { word: (title: string) => `after “${title}”`, then: " on the line" },
    },

    which: {
      project: "Which project?",
      place: "Where on the line?",
      route: "Which route?",
      model: "Which model?",
      effort: "Which effort?",
    },
    otherProject: "Your words stay. The rest is filled in anew.",
    atTheEnd: "At the end",
    afterOne: "After one I choose",
    afterMore: "Then it also waits until that one has landed.",
    whichTask: "After which task?",
    lock: "Asks for your passkey.",
    locked: "This one asks for your passkey when you put the task on the line.",
    take: "Take it",
    takePlace: "Take this place",
    goBack: "Go back",

    signature: "Your signature",
    signs: (title: string) => `It is for this task alone: “${title}”. Without it, the task does not go on the line.`,
    noPasskeys: wordsOfNotSigned({ kind: "unavailable" }),
    unsure: wordsOfNotSigned({ kind: "unreached" }),
    notArrived: "The Mac did not answer and knows of no new task. Look on the line before you add it again.",

    there: "It is on the line",
    done: "Done",
    show: "Show it on the line",
  },
} as const;

/** Why a task was not put on the line. */
export function wordsOfNotAdded(why: WhyNotDone): string {
  if (why.kind === "not-done") return why.says;
  return why.kind === "not-arrived" ? WORDS.adding.notArrived : wordsOfProblem(why);
}

/** The same sentence, with each figure on one line with its sign. */
export const unbroken = (said: string): string => said.replaceAll(" %", "\u00a0%");

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"] as const;

/** The same words as the engine's on a stop. */
export function wordsOfSince(since: Since): string {
  if (since.on === "yesterday") return "Since yesterday";
  if (since.on !== "day") return `Since this ${since.on}`;
  const { date, isThisYear } = since;
  return `Since ${date.getDate()} ${MONTHS[date.getMonth()]}${isThisYear ? "" : ` ${date.getFullYear()}`}`;
}
