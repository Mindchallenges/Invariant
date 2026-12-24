import { type SignState, wordsOfProblem } from "../../../sdk";
import type { Why } from "../use-cases/changing";

const hour = (at: number) => (at % 24 === 0 ? "midnight" : `${at} o’clock`);

/** The words of this feature's own controls. What is said of a setting comes from the Mac. */
export const WORDS = {
  tab: "Settings",
  opening: "Opening it.",
  projects: "Projects",
  unread: "cannot be read",
  fewer: "Show fewer",
  onThisMac: "On this Mac",
  now: "now",
  lock: {
    looser: "Asks for your passkey when it gets looser.",
    always: "Every change asks for your passkey.",
    choice: "Asks for your passkey.",
  },
  stands: "Now:",
  always: "Every change here asks for your passkey.",
  field: (unit: string | null) => (unit === null ? "New value" : `New value, in ${unit}`),
  entries: "Put a comma between two of them.",
  mapping: "Names with their values, in one pair of curly brackets, with commas between them.",
  from: "From",
  to: "To",
  hour,
  noHour: "Pick an hour",
  becomes: (value: string) => `It becomes: ${value}`,
  leftOut: (name: string, why: string) => `${name} is left out. ${why}`,
  wait: "One moment",
  save: "Save",
  sign: "Sign and save",
  noPasskeys: "This browser cannot ask for a passkey.",
  atTheMac: "Run this line at the Mac:",
  copy: "Copy",
  copied: "Copied.",
  marked: "The line is marked. Copy it from there.",
  before: "Before:",
  after: "After:",
  kept: "Your signature is kept with the change. Without it, the new value is refused.",
  usePasskey: "Use my passkey",
  goBack: "Go back",
  unsure: "The Mac did not answer. Looking whether the change arrived there.",
  notChanged: (name: string, why: string | null) => `Not changed in ${name}. ${why ?? ""}`.trim(),
  done: "Done",
} as const;

/** Why nothing was saved. */
export function wordsOfWhy(why: Why): string {
  switch (why.kind) {
    case "not-done":
      return why.says;
    case "not-arrived":
      return "The Mac did not answer and knows of no change. Nothing was saved.";
    default:
      return wordsOfProblem(why);
  }
}

type NotSigned = Extract<SignState<unknown>, { step: "not-signed" }>["why"];

export function wordsOfNotSigned(why: NotSigned): string {
  switch (why.kind) {
    case "unavailable":
      return WORDS.noPasskeys;
    case "not-given":
      return "No passkey was given, so nothing is changed. Try again, or go back.";
    case "failed":
      return "The passkey could not be used, so nothing is changed. Try again, or go back.";
    case "unreached":
      return WORDS.unsure;
    default:
      return wordsOfProblem(why);
  }
}
