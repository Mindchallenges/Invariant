/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/lines.schema.json 39bb5c241e841925e0bc05e83a3039c0a979bb4aee57c81440b73a40e11c3eb1
 * oracle-app/scripts/lib/schema.mjs 1455ef915bd3c2d00dd95be15cbdfbf9e3dcb3a8cf91e7f4c7c24cd0ee86f8a8
 */
import type { Route } from "../../../sdk/entities";

/**
 * One thing that may be done, as a button.
 *
 * ``confirm`` is the key to ask about before it runs, ``opens`` what it only shows; exactly one of them is set. ``note`` names a field that must be filled first, or null.
 */
export type Action = {
  readonly confirm: string | null;
  readonly id: string;
  readonly note: string | null;
  readonly opens: Opens | null;
  readonly words: string;
};

/**
 * One thing that waits for the user, or a row that folds several.
 *
 * ``project``, ``name`` and ``tint`` are null for the Mac itself. ``still`` says what stands still meanwhile and ``since`` when it began, in seconds since 1970. ``where`` says where to act when nothing can be done here. ``holds`` are the cards a fold opens in place, empty for a card.
 */
export type Card = {
  readonly action: Action | null;
  readonly holds: ReadonlyArray<Card>;
  readonly key: string;
  readonly kind: "signature" | "question" | "permission" | "input" | "stuck" | "finished" | "docs" | "lost" | "circle" | "not_started" | "go_ahead" | "loosened" | "later" | "loop" | "never" | "problem" | "offer";
  readonly name: string | null;
  readonly project: string | null;
  readonly says: string;
  readonly session: string | null;
  readonly since: number | null;
  readonly still: string | null;
  readonly tint: number | null;
  readonly where: string | null;
};

/** One figure under the lines, and what it opens, or null. */
export type Count = {
  readonly id: string;
  readonly opens: Opens | null;
  readonly says: string;
};

/** A name and its value, for what is technical. */
export type Detail = {
  readonly name: string;
  readonly value: string;
};

/** What is not drawn at one end of a line: how many tasks, in words too, and the key of the last stop that is drawn, from which more is asked for. */
export type End = {
  readonly at: string;
  readonly count: number;
  readonly says: string;
};

/**
 * One project around now.
 *
 * ``tint`` is its colour's number and ``says`` the line's own sentence. ``earlier`` and ``later`` are null where everything is drawn. ``rests`` says that nothing runs, waits or is to come, and ``unread`` why the project cannot be read, or null.
 */
export type Line = {
  readonly earlier: End | null;
  readonly later: End | null;
  readonly name: string;
  readonly next: ReadonlyArray<Stop>;
  readonly now: ReadonlyArray<Stop>;
  readonly past: ReadonlyArray<Stop>;
  readonly project: string;
  readonly rests: boolean;
  readonly says: string;
  readonly tint: number;
  readonly tone: "plain" | "warn" | "bad";
  readonly totals: string;
  readonly unread: string | null;
};

/**
 * The first screen: what waits for the user, every project's line, the counts.
 *
 * ``nothing`` is the sentence for when nothing waits, else null. ``resting`` counts the projects with nothing to do where they are too many to draw.
 */
export type Lines = {
  readonly counts: ReadonlyArray<Count>;
  readonly lines: ReadonlyArray<Line>;
  readonly nothing: string | null;
  readonly resting: string | null;
  readonly waits: ReadonlyArray<Card>;
};

/**
 * What a tap shows: a screen of the app, a screen of today's page, or a stop.
 *
 * ``to`` is the screen's name, or the stop's key; ``query`` is what the screen is told beside it.
 */
export type Opens = {
  readonly kind: "screen" | "today" | "stop";
  readonly query: Readonly<Record<string, string>>;
  readonly to: string;
};

/** One project's screen: its line, whether anything is asked there, how far the running task is, or null, what waits, and what may be done. */
export type Project = {
  readonly actions: ReadonlyArray<Action>;
  readonly asked: string;
  readonly line: Line;
  readonly parts: string | null;
  readonly waits: ReadonlyArray<Card>;
};

/**
 * One task on a line, or several alike as one.
 *
 * ``key`` names the task and never its state, so it stays through a move and the task's own end; nobody takes it apart. ``count`` is 1, or how many tasks it folds. ``says`` is how it stands. ``opens`` is ``task`` for one that has a conversation, whose screen ``/task`` answers for under the same key.
 */
export type Stop = {
  readonly count: number;
  readonly key: string;
  readonly kind: "asks" | "reopening" | "stuck" | "running" | "quiet" | "never" | "held" | "waits" | "offer" | "ready" | "failed" | "finished";
  readonly opens: "sheet" | "task";
  readonly says: string;
  readonly title: string;
};

/**
 * One stop, tapped: how it stands, what that means and what happens if nothing is done, then what may be done, the first of it as the main button.
 *
 * ``opens`` turns ``task`` when it gets its conversation while the sheet is open.
 */
export type StopSheet = {
  readonly actions: ReadonlyArray<Action>;
  readonly facts: ReadonlyArray<Detail>;
  readonly key: string;
  readonly kind: "asks" | "reopening" | "stuck" | "running" | "quiet" | "never" | "held" | "waits" | "offer" | "ready" | "failed" | "finished";
  readonly means: ReadonlyArray<string>;
  readonly name: string;
  readonly opens: "sheet" | "task";
  readonly project: string;
  readonly stands: string;
  readonly technical: ReadonlyArray<Detail>;
  readonly tint: number;
  readonly title: string;
};

/** More stops of one side, in the line's order, and what is left beyond them. */
export type Stops = {
  readonly end: End | null;
  readonly stops: ReadonlyArray<Stop>;
};

export const getLines: Route<null, Lines> = { method: "GET", path: "/api/v1/lines" };

export const getLine: Route<null, Project> = { method: "GET", path: "/api/v1/line" };

export const getStops: Route<null, Stops> = { method: "GET", path: "/api/v1/stops" };

export const getStop: Route<null, StopSheet> = { method: "GET", path: "/api/v1/stop" };
