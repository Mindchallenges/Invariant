import { type Answer, type Route, addressOf, answered, failed } from "../../../sdk/entities";
import type { Reader, Sender } from "../../../sdk/use-cases";
import type { Asked, Conversation, Earlier, Follows, Opens, Prompt, Sent, Step, Stopped, Task, Turn, Way } from "../entities/contract";

/** What the hand clock says when a test begins, in the Mac’s seconds. */
export const NOW = 1000;
export const KEY = "/work/billing|stop:Q4";
export const TALK = "/work/billing|c1";

export const PERMANENT: Follows = { permanent: true, says: "Permanent. Each change is asked about once. After this one lands, nobody is asked about it again, and later changes are inspected only on what they change themselves.", adds: null };
/** A pass that can be taken out again, though not for this change. */
const FOR_THIS_CHANGE: Follows = { permanent: true, says: "Permanent. You can take the pass out later, but the rule will not ask about this change again: it has landed by then.", adds: null };

const aWay = (id: string, title: string, when: string, more: Omit<Way, "id" | "title" | "when" | "recommended" | "at_mac" | "note" | "line"> & Partial<Way>): Way => ({
  id,
  title,
  when,
  recommended: false,
  at_mac: false,
  note: null,
  line: null,
  ...more,
});

export const FIX = aWay("fix", "Fix the cause", "The agent fixes it. You sign nothing.", {
  recommended: true,
  does: "The agent changes the work until the rule holds. Nothing is let through and no rule changes.",
  reach: "This change.",
  skips: "Nothing.",
  recorded: "In the change itself. No ruling is needed.",
  undo: "Nothing to undo.",
  good: "The rule keeps its meaning, and the next change starts clean.",
  cost: "It takes the agent more time, and sometimes a change of design.",
  then: "The agent goes on and fixes it. You sign nothing.",
  follows: null,
});
export const PASS = aWay("once", "Give it a one-time pass", "Right when the rule is right and this one change has to go first.", {
  does: "Lets this change pass this one rule, once. The rule stays as it is.",
  reach: "This rule, in this one landing. Every other rule still holds.",
  skips: "What this rule found, or its missing or failed inspection. What nobody could read or run is never let through.",
  recorded: "With the task, on this Mac, and named under Inspections once the work lands. When you sign it, the project’s log of signed rulings keeps it too. The house rules do not show it.",
  undo: "Before the landing it can be taken back. After it, only a new change repairs the work.",
  good: "It is the smallest step: one landing, and no rule changes.",
  cost: "The house rules do not show it. If the rule is wrong it stays wrong and stops the next change too.",
  then: "A choice that needs your signature comes back here for you to sign.",
  follows: PERMANENT,
});
export const FILE = aWay("file", "Give this file a standing pass", "Right when the rule does not fit what this file is for.", {
  does: "The rule stops asking about this file.",
  reach: "This rule, the whole file (or every file a pattern names), in every change from now on.",
  skips: "Everything this rule would find there, later findings included.",
  recorded: "In the house rules, with your name, the date and your reason. It lands with this change.",
  undo: "A later change takes it out, with no signature.",
  good: "It says openly that the rule does not fit this file.",
  cost: "It also hides mistakes nobody has made yet.",
  then: "A choice that needs your signature comes back here for you to sign.",
  follows: FOR_THIS_CHANGE,
});
const FORCE = aWay("force", "Pass every checkpoint, this once", "Right when a checkpoint is itself broken and the work cannot wait.", {
  at_mac: true,
  line: "invariant pipeline advance --force",
  does: "Takes this one step past every checkpoint that stops it.",
  reach: "Every checkpoint of this step, not only this one. The project’s own steps due there do not run at all.",
  skips: "All of them, also what stops this step beside this.",
  recorded: "With the run, on this Mac, with your reason and each checkpoint it passed, and named under Inspections once the work lands. The house rules do not show it.",
  undo: "None. Only a new change repairs the work.",
  good: "It always works, even when a checkpoint is itself broken.",
  cost: "It lets through what you were not asked about too.",
  then: "Once it has run at the Mac, write to the agent that it can go on.",
  follows: { permanent: true, says: "Permanent. Each change is asked about once. After this one lands, nobody is asked about it again, and later changes are inspected only on what they change themselves.", adds: null },
});

export const STOPPED: Stopped = {
  title: "Open/closed",
  rule: "solid.open-closed",
  found: "The new kind of file was added by changing the same list in three places. The rule wants a new kind to be one new file.",
  follows: PERMANENT,
  ways: { open: [FIX, PASS, FILE, FORCE], withheld: [{ title: "Give this line a standing pass", why: "This rule is about the whole change." }] },
  copies: [],
  technical: [{ name: "Rule", value: "solid.open-closed" }],
};
export const OTHER: Stopped = { ...STOPPED, title: "Plain words", rule: "words.plain", found: null, follows: null, technical: [{ name: "Rule", value: "words.plain" }] };

const step = (id: string, title: string, says: string, words = title) =>
  ({ title, says, action: { id, words, confirm: `do:${id}`, opens: null, note: null } }) as const;

export const TASK: Task = {
  key: KEY,
  project: "/work/billing",
  name: "Billing",
  tint: 0,
  title: "Invoice export",
  route: "a new feature",
  says: "It needs you to look. If you do nothing, it stays as it is.",
  tone: "bad",
  going: ["The last test run had 3 failures.", "The agent has stopped and waits in its conversation on the Mac."],
  stopped: [],
  stopped_more: 0,
  signoff: null,
  answer: null,
  step: step("test", "Run the tests again", "It runs the tests this task last ran, in its own folder, and writes down the result. Nothing else changes."),
  last: [
    { by: "you", text: "Use the short date in the file’s name.", at: NOW - 7200 },
    { by: "agent", text: "Done. Three tests still expect the long one.\nShall I change them?", at: NOW - 720 },
  ],
  conversation: TALK,
  closed: null,
  can_tell: true,
  why_not: null,
  far: {
    says: "5 of 7 parts of its plan are done.",
    parts: [
      { title: "Design", says: "done", here: false },
      { title: "Tests first, then the code", says: null, here: false },
      { title: "Checking", says: "here now, 3 tests fail", here: true },
      { title: "Landing", says: "comes last", here: false },
    ],
  },
  more: [
    step("terminal", "Open in Terminal", "Shows its conversation on the Mac’s screen."),
    { title: "Read its design", says: "The page in the Library it is built from.", action: { id: "design", words: "Read its design", confirm: null, opens: { kind: "screen", to: "page", query: { page: "export" } }, note: null } },
    { title: "Show it on the line", says: "Where it stands on Billing’s line.", action: { id: "line", words: "Show it on the line", confirm: null, opens: { kind: "screen", to: "project", query: { project: "/work/billing" } }, note: null } },
  ],
  recent: [
    { says: "The test run failed", at: NOW - 720, job: "j7" },
    { says: "Its plan was changed", at: NOW - 86_400, job: null },
  ],
  facts: [{ name: "Runs on", value: "a large model" }],
  technical: [{ name: "Task", value: "1f2e3d4c" }],
};

const opening = (id: string, words: string, opens: Opens) => ({ id, words, confirm: null, opens, note: null });

/** What an agent waits for in Oracle, and in its own conversation. */
export const QUESTION: Step = {
  title: "Answer its question",
  says: "Which date goes into the file’s name?",
  action: opening("question", "Open the question", { kind: "screen", to: "question", query: { id: "0a" } }),
};
export const PERMISSION: Step = {
  title: "Answer the agent",
  says: "It asks for your permission in its conversation, where you see exactly what for.",
  action: opening("conversation", "Open the conversation", { kind: "screen", to: "conversation", query: { of: TALK } }),
};

export const HELD_UP: Task = {
  ...TASK,
  says: "The agent waits for you to choose. Nothing more happens here until you do.",
  tone: "warn",
  going: [],
  stopped: [STOPPED],
  step: null,
};
export const CANNOT_TELL: Task = {
  ...HELD_UP,
  says: "The agent waits for you to choose. Tell it on the Mac: nothing more happens here until you do.",
  can_tell: false,
  why_not: "This page cannot write to the task’s conversation. Answer it on the Mac.",
  stopped: [
    {
      ...STOPPED,
      copies: [
        { way: "fix", text: "Fix what stops the landing.", run: false },
        { way: "once", text: "invariant guidelines override solid.open-closed", run: true },
      ],
    },
  ],
};

export const sent = (state: Sent["state"], says: string, more: Partial<Sent> = {}): Sent => ({
  id: "s1", of: TALK, kind: "message", state, says, tone: "plain", text: null, until: null, back: null, again: false, ...more,
});
export const HELD = sent("held", "Sending", { until: NOW + 4, back: "Undo" });
export const QUEUED = sent("queued", "It is sent when the agent is done", { back: "Take it back" });
export const DELIVERED = sent("delivered", "Delivered");
export const TAKEN_BACK = sent("cancelled", "Taken back. Nothing was sent.");
export const REFUSED = sent("refused", "Not sent: someone is typing on the Mac.", { tone: "bad", again: true });
export const UNSURE = sent("not_confirmed", "Not confirmed. Look at it on the Mac.", { tone: "bad" });

/** The same as the answer to a sending has it: with what is typed. */
export const posted = (one: Sent, text: string, more: Partial<Sent> = {}): Sent => ({ ...one, text, ...more });

export const you = (key: string, text: string, more: Partial<Turn> = {}): Turn => ({ key, by: "you", text, at: NOW - 600, cut: false, steps: [], going: false, ...more });
export const agent = (key: string, text: string, more: Partial<Turn> = {}): Turn => ({ ...you(key, text), by: "agent", ...more });
export const steps = (key: string, lines: readonly string[], more: Partial<Turn> = {}): Turn => ({
  ...you(key, `${lines.length} steps on the Mac`), by: "steps", steps: lines, ...more,
});

export const PERMIT: Prompt = {
  kind: "permission",
  says: "The agent asks to use the terminal",
  short: "Your call: it asks to use the terminal",
  line: "npm run export -- --month 2026-11",
  choices: [
    { number: 1, says: "Yes, this once", more: null },
    { number: 2, says: "Yes, and do not ask again for this", more: "It adds the rule “npm run export:*”." },
    { number: 3, says: "No", more: null },
  ],
  questions: [],
};
export const ALWAYS: Asked = {
  title: "Always allow this?",
  says: "The agent does this now, and may then do everything this rule covers without asking you, in every conversation that works in the same folder of Billing. What is asked stands here as far as the Mac shows it: a long line may be cut, and of a file only its name stands here, not what is written into it.",
  line: "npm run export -- --month 2026-11",
  adds: "npm run export:*",
  kept: "It is kept on the Mac, in the settings of that folder. You find it in Settings, under “Trusted devices”, and can remove it there.",
  run: "Always allow",
  turn: "yes-2",
  expires: NOW + 120,
};
const WHICH = {
  header: "Date",
  text: "Which date goes into the file’s name?",
  many: false,
  other: true,
  choices: [
    { number: 1, says: "The short one", more: "2026-11" },
    { number: 2, says: "The long one", more: null },
  ],
} as const;
export const ONE_QUESTION: Prompt = { kind: "question", says: "The agent asks you a question", short: "Your call: it asks you a question", line: null, choices: [], questions: [WHICH] };
export const TWO_QUESTIONS: Prompt = {
  ...ONE_QUESTION,
  says: "The agent asks you 2 questions",
  short: "Your call: it asks you 2 questions",
  questions: [WHICH, { header: "Columns", text: "Which columns does it need?", many: true, other: true, choices: [{ number: 1, says: "Number", more: null }, { number: 2, says: "Amount", more: null }] }],
};
/** What the first line says in each, as the Mac has it. */
export const ASKS_PERMISSION: Partial<Conversation> = {
  says: "The agent waits for your yes or no. Nothing more happens here until you answer.", short: "Your call", tone: "warn", asks: PERMIT,
  may: { write: true, stop: false, answer: true, why_not: null, hint: "Message the agent, for when it is done" },
};
export const ASKS_QUESTION: Partial<Conversation> = { ...ASKS_PERMISSION, says: "The agent waits for your answer. Nothing more happens here until you give it.", asks: ONE_QUESTION };
export const BUSY: Partial<Conversation> = {
  says: "No calls for you here. The agent is under way; what you write is sent when it is done with this turn.", short: "Under way", tone: "plain",
  may: { write: true, stop: true, answer: false, why_not: null, hint: "Message the agent, for when it is done" },
};
export const READ_ONLY: Partial<Conversation> = {
  turn: null,
  may: { write: false, stop: false, answer: false, why_not: "You can read here, but not write: Oracle does not reach the place where this conversation is open. Write to the agent there.", hint: "" },
};

export const conversation = (sends: readonly Sent[] = [], more: Partial<Conversation> = {}): Conversation => ({
  of: TALK,
  task: KEY,
  project: "/work/billing",
  name: "Billing",
  tint: 0,
  title: "Invoice export",
  says: "The agent waits for your reply. Nothing more happens here until you write.",
  short: "Your call",
  tone: "warn",
  answer: null,
  turns: [{ key: "t9", by: "agent", text: "Done.", at: NOW, cut: false, steps: [], going: false }],
  joins: null,
  mark: "m1",
  earlier: null,
  unread: null,
  asks: null,
  may: { write: true, stop: false, answer: false, why_not: null, hint: "Message the agent" },
  sends,
  commands: [
    { command: "/compact", does: "Make the conversation shorter" },
    { command: "/clear", does: "Start the conversation anew" },
  ],
  turn: "turn-1",
  boot: "b",
  ...more,
});

export const UNREACHED = failed({ kind: "unreached" });
export const refused = (says: string, status = 409) => failed({ kind: "refused", says, status });

type Said<T> = () => Answer<T> | Promise<Answer<T>>;

/** A Mac whose answers a test sets, by the path below the interface. */
export function aMac(task: Task = TASK) {
  const sends: { readonly to: string; readonly body: unknown }[] = [];
  const looks: string[] = [];
  const mac = {
    "/task": (() => answered(task)) as Said<Task>,
    "/conversation": (() => answered(conversation())) as Said<Conversation>,
    "/conversation/earlier": (() => UNREACHED) as Said<Earlier>,
    "/conversation/choice": (() => answered(ALWAYS)) as Said<Asked>,
    "/conversation/send": (() => answered(HELD)) as Said<Sent>,
    "/conversation/stop": (() => answered(sent("held", "Stopping", { kind: "interrupt", until: NOW + 4, back: "Undo" }))) as Said<Sent>,
    "/conversation/answer": (() => answered({ ...HELD, kind: "question" })) as Said<Sent>,
    "POST /conversation/choice": (() => answered(sent("due", "Sending", { kind: "permission" }))) as Said<Sent>,
    "/conversation/undo": (() => answered(TAKEN_BACK)) as Said<Sent>,
  };
  const toOf = ({ method, path }: Route<unknown, unknown>) => {
    const to = path.replace("/api/v1", "");
    // One path, two routes: what a choice would do, and the yes to it.
    return (method === "POST" && to === "/conversation/choice" ? `${method} ${to}` : to) as keyof typeof mac;
  };
  const reader: Reader = {
    async read(route, asked) {
      looks.push(addressOf(route, {}, asked?.query).replace("/api/v1", ""));
      return (await (mac[toOf(route)] ?? (() => UNREACHED))()) as Answer<never>;
    },
  };
  const sender: Sender = {
    async send(route, body) {
      sends.push({ to: toOf(route), body });
      return (await (mac[toOf(route)] ?? (() => UNREACHED))()) as Answer<never>;
    },
  };
  return { mac, sent: sends, looks, reader, sender };
}

/** A page a test hides and shows again. */
export function aPage(isSeen = true) {
  const watching = new Set<(isSeen: boolean) => void>();
  let seen = isSeen;
  return {
    sight: { isSeen: () => seen, watch: (changed: (isSeen: boolean) => void) => (watching.add(changed), () => void watching.delete(changed)) },
    looked(now: boolean) {
      seen = now;
      for (const changed of watching) changed(now);
    },
    /** How many still listen. */
    listening: () => watching.size,
  };
}

/** An answer that comes when the test lets it. */
export function later<T>() {
  let come: (answer: Answer<T>) => void = () => {};
  const answer = new Promise<Answer<T>>((done) => (come = done));
  return { say: () => answer, come };
}

export { answered };
