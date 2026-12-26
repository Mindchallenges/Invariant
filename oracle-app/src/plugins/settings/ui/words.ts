import { type Problem, type WhyNotDone, wordsOfNotSigned, wordsOfProblem } from "../../../sdk";
import type { RuleDeed } from "../entities/rule";
import type { AlertFault } from "../use-cases/alerting";
import type { NoAlerts } from "../use-cases/ports";

const many = (count: number, one: string) => `${count} ${one}${count === 1 ? "" : "s"}`;

const hour = (at: number) => (at % 24 === 0 ? "midnight" : `${at} o’clock`);

/** "12 and 40". */
const LINES = new Intl.ListFormat("en-GB");

/** The words of this feature's own controls. What is said of a setting comes from the Mac. */
export const WORDS = {
  tab: "Settings",
  opening: "Opening it.",
  projects: "Projects",
  unread: "cannot be read",
  fewer: "Show fewer",
  more: (count: number) => `${count} more`,
  toSettings: "To the settings",
  counted: (title: string, count: number) => (count === 0 ? title : `${title}, ${count}`),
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
  goBack: "Go back",
  tryAgain: "Try again",
  signature: "Your signature",
  rules: {
    title: "House rules",
    one: "A house rule",
    changed: "Changed by you",
    all: "All rules, by topic",
    add: "Add a rule",
    asks: "What it asks",
    passes: "Allowed to break it",
    change: "Change it",
    toList: "To the house rules",
    kept: "Your signature is kept with the change. Without it, nothing changes.",
    signedLines: "The exact lines you sign",
    lines: "The exact lines",
    sign: {
      pass: "Sign and allow",
      hold: "Sign and save",
      words: "Sign and save",
      remove: "Sign and remove",
      add: "Sign and add",
    } satisfies Record<RuleDeed, string>,
    why: "Why",
    file: "Which file",
    fileHint: "As it stands in the project, with its folders.",
    passHint: "It stands in the rules, with your name and the date.",
    oneFile: "One file",
    oneLine: "One line in a file",
    oneLineMore: "If the line changes, the rule asks again.",
    whichLine: "Which line",
    looking: "Looking for the lines that break it.",
    at: (lines: readonly number[]) => `${lines.length === 1 ? "Line" : "Lines"} ${LINES.format(lines.map(String))}`,
    how: "How should it hold?",
    text: "The words",
    places: "Where it holds",
    placesHint: "Put a comma between two places.",
    gone: (places: readonly string[]) => `Not there any more: ${places.join(", ")}.`,
    come: (places: readonly string[]) => `There from now on: ${places.join(", ")}.`,
    before: "The words as they were:",
    name: "Its name",
    level: "How it holds",
    addAbout: "Every change after this one is held to it.",
    addKind: "An agent judges each change by it. A rule that a program checks is added at the Mac.",
  },
  devices: {
    title: "Trusted devices and passkeys",
    list: "Trusted devices",
    trust: "Trust another device",
    here: "On this device",
    alerts: "Alerts",
    on: "On",
    off: "Off",
    unread: "Cannot be read",
    permissions: "Standing permissions",
    signing: "Signing",
    signers: "Who can sign",
    atTheMac: "It is done at the Mac.",
    remove: "Remove",
    out: "Oracle is closed here now.",
    trustAgain: "Trust it again",
  },
  trusting: {
    title: "Trust another device?",
    says: "You get a link and a code. They work once, for five minutes.",
    usePasskey: "Use my passkey",
    open: "Open Oracle there",
    copy: "Copy the link",
    stop: "Stop, trust nothing",
    alone: "If you do nothing, the code ends by itself and no device is added.",
    /** How long the code still works. This device's clock may be a little off, so it is never said to be over. */
    left(seconds: number): string {
      if (seconds <= 0) return "It is about to end.";
      const [minutes, rest] = [Math.floor(seconds / 60), seconds % 60];
      const parts = [minutes > 0 && many(minutes, "minute"), rest > 0 && many(rest, "second")];
      return `It works for ${parts.filter(Boolean).join(" and ")} more.`;
    },
  },
  removing: {
    title: "Remove this device?",
    says: "It is out at once: it sees nothing any more and gets no alerts. If it can sign, remove its passkey too, under “Who can sign”.",
    remove: "Remove the device",
    over: "This device",
    titleHere: "Remove the device in your hand?",
    saysHere: (isAlone: boolean) =>
      `Oracle closes here at once. To see it again you must trust this device anew from ${isAlone ? "the Mac" : "another one or the Mac"}.`,
    removeHere: "Remove this device",
    free: "It makes things safer, so it needs no passkey.",
  },
  permission: {
    over: (project: string) => `In ${project}`,
    title: "Ask me again for this?",
    says: (project: string) =>
      `The agent asks you again before it runs this line in ${project}. If you go back, the permission stays and the agent goes on using it.`,
    remove: "Remove the permission",
    removed: "Removed. The agent asks you again from now on.",
  },
  task: {
    title: "Model and effort",
    model: "Model",
    effort: "Effort",
    toLines: "Opening the lines.",
    lines: "To the lines",
    /** What becomes of the signature, and of nothing where none is given. */
    kept: (isAlone: boolean) =>
      isAlone
        ? "Your signature is kept with the task. Without it nothing is changed: the task keeps the model and the effort it has."
        : "Your signature is kept with the tasks. Without it nothing is changed: the tasks keep the model and the effort they have.",
  },
  alerts: {
    over: "On this device",
    title: "Alerts on this device",
    about: "Your calls, and what the lines report. Never for an inspection.",
    letGo: "This browser has let go of them, so none arrive here.",
    turnOn: "Turn them on",
    turnOff: "Turn them off",
    test: "Send a test alert",
    sent: "Sent. It should be here in a moment.",
    /** What only the browser knows. */
    cannot: {
      refused: "They were refused in the settings of this device. Allow them there for Oracle, then come back here.",
      "home-screen": "Put Oracle on the home screen first and open it from there. Then turn them on here.",
      unknown: "This browser knows no alerts. Open Oracle in another browser to have them.",
    } satisfies Record<NoAlerts, string>,
  },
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

/** Why nothing came of a tap: on the alerts, or on what is taken back or ended. Nothing is tried again by itself there. */
export function wordsOfFault(fault: AlertFault | Problem): string {
  switch (fault.kind) {
    case "not-allowed":
      return "They were not allowed, so nothing is changed.";
    case "failed":
      return "This browser could not turn them on. Try again.";
    case "unreached":
      return "The Mac did not answer. Try again.";
    default:
      return wordsOfProblem(fault);
  }
}
