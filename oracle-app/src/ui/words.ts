import type { Ago } from "../entities/ago";
import type { Problem } from "../entities/answer";
import type { DrawingFault } from "../entities/drawing";
import type { Freshness } from "../entities/poll";
import type { ActionState } from "../use-cases/action";
import type { ChangeState } from "../use-cases/change";

/**
 * The words of the host's own controls. What is said about a project comes from
 * the engine as text; a plug-in keeps the words of its own controls beside it.
 */
export const WORDS = {
  title: "Oracle",
  screens: "Screens",
  today: "Today’s page",
  close: "Close",
  nothingInstalled:
    "No part of the oracle is installed in this page, so it cannot show your calls.",
  notFoundTitle: "There is no such page",
  notFound: "No calls for you here: the address leads nowhere.",
  toFront: "Open the oracle",
  brokenTitle: "This page could not be drawn",
  broken: "Your projects are not touched by it. Load the page again.",
  loadAgain: "Load it again",
  technical: "Technical details",
  careful: "Be careful.",
  /** What an action wants to know first, by the name the engine has for it. */
  notes: { reason: { label: "Why is it done?", hint: "One sentence. It is kept with the task." } },
  note: { label: "Say why", hint: "One sentence." },
  goOn: "Go on",
  calling: { says: "Something else asks for you", open: "Look at it", notNow: "Not now" },
  marked: (words: readonly string[]) => `Marked: ${words.map((word) => `“${word}”`).join(", ")}.`,
  lettersLeft: (count: number) => (count === 1 ? "1 letter left" : `${count} letters left`),
  lettersOver: (count: number) => (count === 1 ? "1 letter too many" : `${count} letters too many`),
  action: {
    title: "One moment",
    asking: "Asking the Mac what this would do.",
    ends: "It closes or deletes:",
    running: "It is under way on the Mac. You can close this, it goes on by itself.",
    output: "Show the full output",
    exact: "Exact command and folder",
    /** What the Mac calls the exact command among the details of a sheet. */
    command: "Command",
    nothingYet: "Nothing happens unless you confirm it.",
    stands: (left: string) => `It can be confirmed for ${left}.`,
    over: "It can no longer be confirmed.",
    goBack: "Go back",
    tryAgain: "Try again",
    notDone: "It was not done",
    notKnown: "It is not known how it ended",
    askAgain: "Look again",
    done: "Done",
    /** Where the Mac keeps what was done from its devices, and how that ended. */
    record: [{ name: "Its record on the Mac", value: "web/actions.log, in Oracle’s own folder" }],
  },
  line: {
    copy: "Copy",
    copied: "Copied.",
    marked: "The line is marked. Copy it from there.",
  },
  passkey: {
    before: "Before:",
    after: "After:",
    use: "Use my passkey",
    wait: "One moment",
    goBack: "Go back",
    none: "This browser cannot ask for a passkey.",
    unsure: "The Mac did not answer. Looking whether the change arrived there.",
  },
  ways: {
    recommended: "Recommended",
    atTheMac: "Only at the Mac",
    parts: {
      reach: "How far it reaches",
      skips: "What is not checked",
      recorded: "Where it is recorded",
      undo: "How it is undone",
      good: "For",
      cost: "Against",
    },
    more: "Say more to the agent, if you like",
    run: "Run this line at the Mac:",
    copy: "Copy the line",
    withheld: "Not possible here",
    withheldUnder: "What you might look for and will not find, and why.",
  },
  drawing: {
    larger: "Make the drawing larger",
    whole: "The drawing",
    cannot: "This drawing cannot be shown.",
  },
} as const;

/** Today's page has a dot for the comma; in this typeface it sticks to the next word. */
export function wordsOfAge(freshness: Freshness): string {
  if (freshness.kind === "never") return "Stale, not updated yet";
  const state = freshness.kind === "live" ? "Live" : "Stale";
  return `${state}, updated ${freshness.seconds} s ago`;
}

/** Why something could not be read, and what comes of it. A refusal has the engine's own words. */
export function wordsOfProblem(problem: Problem, failures = 1): string {
  switch (problem.kind) {
    case "unpaired":
      return "This device is not trusted any more. Trust it again from another one or the Mac.";
    case "moved":
      return "The page moved to HTTPS. Opening it there.";
    case "other-version":
      return "The Mac has a newer page than this one. It opens by itself once nothing is being typed.";
    case "too-long":
      return "This is too long to send. Make it shorter.";
    case "refused":
      return problem.says;
    case "unreached":
      return failures === 1
        ? "The Mac did not answer. Trying again."
        : `The Mac did not answer ${failures} times in a row. Trying again.`;
  }
}

/** The same in the header, which goes on reading and stands above everything that is old by now. */
export function wordsOfHeader(problem: Problem, failures: number): string {
  const says = wordsOfProblem(problem, failures);
  if (problem.kind === "refused") return `${says} Trying again.`;
  return problem.kind === "unpaired" ? `${says} Until then nothing here is up to date.` : says;
}

/** Why an action went no further, and what that means for the reader. */
export function wordsOfStop({ why }: Extract<ActionState, { step: "stopped" }>): string {
  switch (why.kind) {
    case "gone":
      return "The Mac started again and no longer knows how this ended. Look at how things stand now.";
    case "unsure":
      return "The Mac did not answer, so it may or may not have been done. Look at how things stand now.";
    case "unreached":
      return "The Mac did not answer. Nothing was done.";
    default:
      return wordsOfProblem(why);
  }
}

type NotSigned = NonNullable<ChangeState["notSigned"]>;

/**
 * Why a passkey signed nothing, and what may be done now, as it is said of a change.
 *
 * @param own a feature's own sentences, by the reason, where it signs something else
 */
export function wordsOfNotSigned(why: NotSigned, own: Partial<Record<NotSigned["kind"], string>> = {}): string {
  const said = own[why.kind];
  if (said !== undefined) return said;
  switch (why.kind) {
    case "unavailable":
      return WORDS.passkey.none;
    case "not-given":
      return "No passkey was given, so nothing is changed. Try again, or go back.";
    case "failed":
      return "The passkey could not be used, so nothing is changed. Try again, or go back.";
    case "unreached":
      return WORDS.passkey.unsure;
    default:
      return wordsOfProblem(why);
  }
}

export function wordsOfAgo({ count, unit }: Ago): string {
  if (unit === "now") return "just now";
  return `${count} ${unit}${count === 1 ? "" : "s"} ago`;
}

/** How long something is still good for, from how long ago now will be then. */
export const wordsOfLeft = ({ count, unit }: Ago): string =>
  unit === "now" ? "less than a minute" : `${count} ${unit}${count === 1 ? "" : "s"}`;

export const wordsOfNote = (name: string): { readonly label: string; readonly hint: string } =>
  name === "reason" ? WORDS.notes.reason : WORDS.note;

export function wordsOfFault(fault: DrawingFault): string {
  switch (fault) {
    case "long":
      return "It is longer than a drawing may be here.";
    case "unreadable":
      return "Its text has a mistake in it.";
    case "slow":
      return "It took too long.";
  }
}
