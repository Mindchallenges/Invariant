import type { Card, End, Line, Lines, Project, Stop, StopSheet, Stops } from "../entities/contract";

/** What the engine answers, made up: "Billing" and "Website", with little said of each. */
export const BILLING = "/work/billing";
export const WEBSITE = "/work/website";

export const good = <T>(data: T) => ({ ok: true, data }) as const;
export const refused = (says: string, status = 404) =>
  ({ ok: false, problem: { kind: "refused", says, status } }) as const;

export const keyOf = (id: string, project = BILLING) => `${project}|stop:${id}`;

export const stop = (id: string, kind: Stop["kind"] = "finished", more: Partial<Stop> = {}): Stop => ({
  key: keyOf(id),
  kind,
  count: 1,
  title: `Task ${id}`,
  says: kind,
  opens: "sheet",
  ...more,
});

/** Finished ones with the numbers from the first to the last. */
export const run = (first: number, last: number, kind: Stop["kind"] = "finished"): Stop[] =>
  Array.from({ length: last - first + 1 }, (_none, n) => stop(`Q${first + n}`, kind));

export const end = (count: number, word: string, at: string): End => ({ count, says: `${count} ${word}`, at: keyOf(at) });

export const line = (more: Partial<Line> = {}): Line => ({
  project: BILLING,
  name: "Billing",
  tint: 0,
  says: "Under way",
  tone: "plain",
  totals: "2 to do, 3 finished",
  past: run(1, 3),
  now: [stop("Q4", "running")],
  next: [stop("Q5", "ready"), stop("Q6", "waits")],
  earlier: null,
  later: null,
  rests: false,
  unread: null,
  ...more,
});

export const card = (id: string, more: Partial<Card> = {}): Card => ({
  key: `card:${id}`,
  kind: "never",
  project: BILLING,
  name: "Billing",
  tint: 0,
  says: `${id} is cut off.`,
  still: null,
  since: null,
  action: { id: "choose", words: "Choose what to do", confirm: null, opens: { kind: "stop", to: keyOf("Q5"), query: {} }, note: null },
  where: null,
  session: null,
  holds: [],
  ...more,
});

export const lines = (more: Partial<Lines> = {}): Lines => ({
  nothing: "No calls for you.",
  waits: [],
  lines: [line()],
  resting: null,
  counts: [],
  ...more,
});

export const project = (more: Partial<Project> = {}): Project => ({
  line: line(),
  asked: "No calls for you here.",
  parts: null,
  waits: [],
  actions: [],
  technical: [],
  ...more,
});

export const sheet = (more: Partial<StopSheet> = {}): StopSheet => ({
  key: keyOf("Q5"),
  kind: "ready",
  project: BILLING,
  name: "Billing",
  tint: 0,
  title: "Task Q5",
  stands: "Next to depart.",
  means: ["Nothing holds it.", "It starts when its turn comes."],
  actions: [],
  facts: [],
  technical: [],
  opens: "sheet",
  ...more,
});

export const stops = (found: readonly Stop[], left: End | null = null): Stops => ({ stops: found, end: left });

export const at = (path: string, query: Record<string, string> = {}) => {
  const asked = new URLSearchParams(query).toString();
  return `GET /api/v1/${path}${asked ? `?${asked}` : ""}`;
};
