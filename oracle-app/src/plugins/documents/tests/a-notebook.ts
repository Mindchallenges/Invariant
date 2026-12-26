import type { Answer } from "../../../sdk/entities";
import type { Note, NoteKept, Notes, Opens, Sent, TaskBehind, TasksBehind, Told } from "../entities/contract";
import { block, node, page, paragraph, part } from "./a-library";
import recorded from "./recorded.json";

/** Answers recorded from the engine (tests/notes_page.py), over a project that does not exist. */
export const STATES = recorded.states as unknown as Record<keyof typeof recorded.states, Note>;
export const PAGES = recorded.pages as unknown as Record<keyof typeof recorded.pages, Notes>;
export const KEPT = recorded.kept as unknown as Record<keyof typeof recorded.kept, NoteKept>;
const BEHIND = recorded.behind as unknown as Record<keyof typeof recorded.behind, TasksBehind>;
const SENT = recorded.sent as unknown as Record<keyof typeof recorded.sent, Sent>;

const [TASK] = BEHIND.one.tasks as readonly [TaskBehind];

/** What shows a task on the line, of this page's project and with a key a test can read. */
const stopAt = (stop: string): Opens => ({ ...TASK.opens, query: { ...TASK.opens.query, project: "billing", stop } });
export const LINE = stopAt("s1");

/** A note that waits, on a section of the made-up page. */
export const note = (id: string, more: Partial<Note> = {}): Note => ({
  ...STATES.soon,
  id,
  place: "tokens",
  heading: "Tokens",
  quote: "A token opens one door.",
  words: `Words of ${id}`,
  opens: LINE,
  ...more,
});

export const notes = (more: Partial<Notes> = {}): Notes => ({ ...PAGES.none, ...more });

export const AGENT = { session: "a1", title: "Bill by date" };
export const OTHER = { session: "a2", title: "Letters" };

const NAMED = {
  held: "held",
  queued: "waits",
  typed: "typed",
  delivered: "delivered",
  not_confirmed: "not_confirmed",
  refused: "someone_types",
  cancelled: "taken_back",
} as const satisfies Partial<Record<Sent["state"], keyof typeof SENT>>;

/** A message in a state; one that is held goes out five seconds from a test's first moment. */
export const sent = (state: keyof typeof NAMED, more: Partial<Sent> = {}): Sent => ({
  ...SENT[NAMED[state]],
  id: "m1",
  ...(state === "held" ? { until: 1005 } : {}),
  ...more,
});

export const told = (one: Sent, more: Partial<Told> = {}): Told => ({ place: "tokens", heading: "Tokens", sent: one, ...more });

export const task = (key: string, more: Partial<TaskBehind> = {}): TaskBehind => ({ ...TASK, key, title: `Task ${key}`, opens: stopAt(key), ...more });

export const tasks = (all: TaskBehind[]): TasksBehind => {
  const { none, many } = BEHIND;
  const more = all.length > many.shown ? (many.more ?? "").replace(/^\d+/, `${all.length - many.shown}`) : null;
  return { ...none, tasks: all, more };
};

export const good = <T>(data: T): Answer<T> => ({ ok: true, data });
export const refused = (says: string, status = 409): Answer<never> => ({ ok: false, problem: { kind: "refused", says, status } });
export const UNREACHED: Answer<never> = { ok: false, problem: { kind: "unreached" } };
export const kept = (of: Note | null): Answer<NoteKept> => good({ note: of, refused: null, marks: [] });

/** A page with two sections and a need, under its title. */
export const PAGE = page({
  contents: [
    { depth: 1, part: 0, place: "doors", title: "One bill a month" },
    { depth: 2, part: 0, place: "tokens", title: "Tokens" },
    { depth: 2, part: 0, place: "keys", title: "Keys" },
  ],
  shown: part(
    0,
    [
      block(node("heading", "One bill a month", { level: "1", places: "doors" })),
      block(paragraph("Every door has a lock. Some have two.")),
      block(node("heading", "Tokens", { level: "2", places: "tokens id1" })),
      block(paragraph("A token opens one door. It is good for a day.")),
      block(node("heading", "Keys", { level: "2", places: "keys" })),
      block(node("table", [])),
      block(node("need", [paragraph("A bill has one date.")], { need: "D_1", places: "D_1" })),
    ],
    { needs: { D_1: { id: "D_1", word: "Decision", title: "One date", status: "accepted", fields: [], links: [] } } },
  ),
});
