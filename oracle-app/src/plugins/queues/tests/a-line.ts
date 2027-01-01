import type { Card, Count, End, Line, Lines, Project, Stop, StopSheet, Stops, Suggested, Suggestion, Suggestions } from "../entities/contract";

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
  suggested: [],
  lines: [line()],
  resting: null,
  counts: [],
  ...more,
});

/** How much is free on the Mac, the first of the counts. */
export const space = (more: Partial<Count> = {}): Count => ({
  id: "space",
  says: "137 GB free on the Mac",
  under: "You are told under 100 GB.",
  opens: { kind: "screen", to: "settings", query: { key: "storage.warn_below" } },
  ...more,
});

export const project = (more: Partial<Project> = {}): Project => ({
  line: line(),
  asked: "No calls for you here.",
  parts: null,
  waits: [],
  suggested: null,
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
  suggestion: null,
  ...more,
});

export const suggested = (more: Partial<Suggested> = {}): Suggested => ({
  project: BILLING,
  name: "Billing",
  tint: 0,
  says: "2 suggestions",
  under: "None starts unless you take it. The oldest is from 5 December.",
  opens: { kind: "screen", to: "suggestions", query: { project: BILLING } },
  ...more,
});

export const suggestions = (more: Partial<Suggestions> = {}): Suggestions => ({
  project: BILLING,
  name: "Billing",
  tint: 0,
  title: "2 suggestions",
  says: "Nothing is asked of you. None of them starts unless you take it, and nothing happens if you leave them.",
  rows: [
    { key: keyOf("Q5"), title: "Send one reminder for each customer", under: "Suggested by the backlog, 5 December. 2 others wait for it." },
    { key: keyOf("Q6"), title: "Warn before a rate changes", under: "Suggested by “Round the totals”, 9 December." },
  ],
  away: null,
  put_off: [],
  ...more,
});

export const suggestion = (more: Partial<Suggestion> = {}): Suggestion => ({
  text: "Put the open invoices into one letter.\nDone when a customer gets one.",
  by: "Suggested by the backlog on 5 December.",
  waiting: null,
  names: [],
  later: [
    { words: "Tomorrow", day: "1 January", confirm: "put_off_tomorrow" },
    { words: "Until I look for it", day: null, confirm: "put_off_open" },
  ],
  dismissing: null,
  ...more,
});

export const stops = (found: readonly Stop[], left: End | null = null): Stops => ({ stops: found, end: left });

export const at = (path: string, query: Record<string, string> = {}) => {
  const asked = new URLSearchParams(query).toString();
  return `GET /api/v1/${path}${asked ? `?${asked}` : ""}`;
};
