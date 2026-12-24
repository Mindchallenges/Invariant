import { type WhyNotDone, wordsOfNotSigned, wordsOfProblem } from "../../../sdk";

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
  noPasskeys: wordsOfNotSigned({ kind: "unavailable" }),
  atTheMac: "Run this line at the Mac:",
  kept: "Your signature is kept with the change. Without it, the new value is refused.",
  unsure: wordsOfNotSigned({ kind: "unreached" }),
  notChanged: (name: string, why: string | null) => `Not changed in ${name}. ${why ?? ""}`.trim(),
  done: "Done",
} as const;

/** Why nothing was saved. */
export function wordsOfWhy(why: WhyNotDone): string {
  switch (why.kind) {
    case "not-done":
      return why.says;
    case "not-arrived":
      return "The Mac did not answer and knows of no change. Nothing was saved.";
    default:
      return wordsOfProblem(why);
  }
}
