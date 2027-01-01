/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/lines.schema.json e7b68ea4bb3b86626b98244213134c5b05407114ac2f16b2a327a413271b2c8b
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

/** How it stands. ``stop`` is its key on the line and ``off`` what takes it off again; each is null until that is so. */
export type Added = {
  readonly change: Change;
  readonly off: Action | null;
  readonly stop: string | null;
};

/**
 * What a new task can be in one project.
 *
 * ``says`` is the sheet's first line. ``project`` is the one it is about, null where there is none to pick. ``unread`` says why nothing can be put on its line now, or is null; with it the lists are empty and ``then`` is null. ``then`` is what comes of the task once it is on the line. ``next`` names the first place, and ``ahead`` how many tasks stand before the last one. ``after`` are the tasks it may stand behind, and ``most`` is the letters of its words.
 */
export type Adding = {
  readonly after: ReadonlyArray<AfterTask>;
  readonly ahead: string;
  readonly effort: TaskPicks;
  readonly model: TaskPicks;
  readonly most: number;
  readonly next: string;
  readonly project: string | null;
  readonly projects: ReadonlyArray<ProjectName>;
  readonly route: TaskPicks;
  readonly says: string;
  readonly then: string | null;
  readonly unread: string | null;
};

/** A :class:`Planned` for a new task. ``was`` is how the project's own tasks work and ``becomes`` how this one would, "A new feature, Fable, high effort". ``steps`` is empty. ``title`` is what it will go by, null where it is refused, and ``marks`` are the words that caused a refusal, as they were typed. */
export type AddingPlan = {
  readonly becomes: string | null;
  readonly locked: boolean;
  readonly marks: ReadonlyArray<string>;
  readonly refused: string | null;
  readonly says: string | null;
  readonly signing: SigningOffer | null;
  readonly steps: ReadonlyArray<PlannedStep>;
  readonly title: string | null;
  readonly turn: string | null;
  readonly warning: string | null;
  readonly was: string;
  readonly where: string;
};

/** A task a new one may stand behind: its stop's key, and what it goes by. */
export type AfterTask = {
  readonly key: string;
  readonly title: string;
};

/**
 * How much of the week is used, in percent, and where the lines stop starting tasks.
 *
 * ``stands`` is ``ahead`` once the user let the lines go on without it and nothing was read since. ``used`` and its words ``share`` are null in that case and where it is ``unread``: there is nothing to draw then, and ``last`` says what was known and how it is read again. ``limit`` is drawn as the mark, ``stops`` is how it is said. ``begins`` is when the week starts anew, or null, ``goes`` what goes on at the limit, and ``line`` what is to be run at the Mac once where it was never read, else null. ``action`` is "Go ahead without it" or null, and ``then`` for how long that counts, or why there is none. ``read`` is when it was read, by the Mac's clock, null where nothing is drawn, and ``counts`` what the numbers hold. ``setting`` opens the limit, null where nothing here can change it.
 */
export type Budget = {
  readonly action: Action | null;
  readonly begins: string | null;
  readonly counts: string;
  readonly goes: Goes | null;
  readonly hours: Hours | null;
  readonly last: string | null;
  readonly limit: number;
  readonly line: string | null;
  readonly read: number | null;
  readonly reads: string | null;
  readonly says: string;
  readonly setting: Opens | null;
  readonly share: string | null;
  readonly stands: "normal" | "reached" | "ahead" | "unread";
  readonly stops: string;
  readonly then: string | null;
  readonly used: number | null;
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
  readonly kind: "signature" | "question" | "permission" | "input" | "stuck" | "finished" | "docs" | "lost" | "circle" | "not_started" | "go_ahead" | "loosened" | "later" | "space" | "loop" | "never" | "problem";
  readonly name: string | null;
  readonly project: string | null;
  readonly says: string;
  readonly session: string | null;
  readonly since: number | null;
  readonly still: string | null;
  readonly tint: number | null;
  readonly where: string | null;
};

/**
 * A change that was begun, and how it stands.
 *
 * ``working`` until its request is filed or it is over, ``asks`` with ``ask`` while the passkey is waited for, ``done`` once at least one project was changed, ``not_done`` where none was: it was declined, too late, or could not be written, and ``says`` why. ``says`` is one sentence in every state, "Changed to 85 %." when done. ``holds`` is "In Billing, from the next task on." when done, else null. ``steps`` are there once it is over.
 */
export type Change = {
  readonly ask: SettingAsk | null;
  readonly holds: string | null;
  readonly says: string;
  readonly state: "working" | "asks" | "done" | "not_done";
  readonly steps: ReadonlyArray<ChangedStep>;
  readonly turn: string;
};

/** What became of one project's part. ``why`` is the reason where it was not changed, else null. */
export type ChangedStep = {
  readonly name: string;
  readonly ok: boolean;
  readonly why: string | null;
};

/** One figure under the lines, and what it opens, or null. ``under`` is the smaller line below it, or null. */
export type Count = {
  readonly id: string;
  readonly opens: Opens | null;
  readonly says: string;
  readonly under: string | null;
};

/** A name and its value, for what is technical. */
export type Detail = {
  readonly name: string;
  readonly value: string;
};

/** What is asked before a suggestion is dismissed that others wait for: it and all the ``names``, or ``one``, it alone. ``then`` says what becomes of the others. */
export type Dismissing = {
  readonly all: Action;
  readonly names: ReadonlyArray<string>;
  readonly one: Action;
  readonly says: string;
  readonly then: string;
};

/** What is not drawn at one end of a line: how many tasks, in words too, and the key of the last stop that is drawn, from which more is asked for. */
export type End = {
  readonly at: string;
  readonly count: number;
  readonly says: string;
};

/** What goes on although the limit is reached: the first sentence bold, then the rest. */
export type Goes = {
  readonly first: string;
  readonly rest: string;
};

/** The plan's second limit, over the last five hours. ``share`` is ``used`` in words. */
export type Hours = {
  readonly says: string;
  readonly share: string;
  readonly used: number;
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
 * The first screen: what waits for the user, what is suggested, a row a project, every project's line, the counts.
 *
 * ``nothing`` is the sentence for when nothing waits, else null. ``resting`` counts the projects with nothing to do where they are too many to draw.
 */
export type Lines = {
  readonly counts: ReadonlyArray<Count>;
  readonly lines: ReadonlyArray<Line>;
  readonly nothing: string | null;
  readonly resting: string | null;
  readonly suggested: ReadonlyArray<Suggested>;
  readonly waits: ReadonlyArray<Card>;
};

/** A task as it is wanted. ``after`` is a stop's key for that place and null for the others; ``route``, ``model`` and ``effort`` are null as the project has them. */
export type NewTask = {
  readonly after: string | null;
  readonly effort: string | null;
  readonly model: string | null;
  readonly place: "next" | "end" | "after";
  readonly project: string;
  readonly route: string | null;
  readonly words: string;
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

/** One project's part, by its name. ``refused`` says why it is left out, or null. */
export type PlannedStep = {
  readonly name: string;
  readonly refused: string | null;
};

/** One project's screen: its line, whether anything is asked there, how far the running task is, or null, what waits, how much is suggested, or null, and what may be done. ``technical`` is empty where there is nothing technical to say of it. */
export type Project = {
  readonly actions: ReadonlyArray<Action>;
  readonly asked: string;
  readonly line: Line;
  readonly parts: string | null;
  readonly suggested: Suggested | null;
  readonly technical: ReadonlyArray<Detail>;
  readonly waits: ReadonlyArray<Card>;
};

/** A project to pick for something new. ``tint`` is its colour's number and ``unread`` why it cannot be picked now, or null. */
export type ProjectName = {
  readonly key: string;
  readonly name: string;
  readonly tint: number;
  readonly unread: string | null;
};

/** One time a suggestion can be put off for: its words, its ``day`` in words, or null for none, and the key to ask about. */
export type PutOffFor = {
  readonly confirm: string;
  readonly day: string | null;
  readonly words: string;
};

/** What the passkey gave, and the request it is for. */
export type RunSignature = {
  readonly authenticator_data: string;
  readonly client_data_json: string;
  readonly key_id: string;
  readonly request: string;
  readonly signature: string;
};

/** A turn alone: the yes to a plan, or "Go back" from the passkey. */
export type RunTurn = {
  readonly turn: string;
};

/**
 * What the passkey is asked, all but ``rp_id`` as base64url text.
 *
 * ``request`` is the request that is signed and ``keys`` the keys that may sign it. It stays the same for as long as its change asks, so one that was read a while ago is still good.
 */
export type SettingAsk = {
  readonly challenge: string;
  readonly keys: ReadonlyArray<string>;
  readonly request: string;
  readonly rp_id: string;
};

/** Whether the change can be signed on this page now, and why not, or null. ``line`` is the command that makes the same change at the Mac. */
export type SigningOffer = {
  readonly can: boolean;
  readonly line: string;
  readonly why_not: string | null;
};

/**
 * One task on a line, or several alike as one.
 *
 * ``key`` names the task and never its state, so it stays through a move and the task's own end; nobody takes it apart. ``count`` is 1, or how many tasks it folds. ``says`` is how it stands. ``opens`` is ``task`` for one that has a conversation, whose screen ``/task`` answers for under the same key.
 */
export type Stop = {
  readonly count: number;
  readonly key: string;
  readonly kind: "asks" | "reopening" | "stuck" | "running" | "quiet" | "offer" | "never" | "held" | "waits" | "ready" | "failed" | "finished";
  readonly opens: "sheet" | "task";
  readonly says: string;
  readonly title: string;
};

/**
 * One stop, tapped: how it stands, what that means and what happens if nothing is done, then what may be done, the first of it as the main button.
 *
 * ``opens`` turns ``task`` when it gets its conversation while the sheet is open. ``suggestion`` is null for all that is decided.
 */
export type StopSheet = {
  readonly actions: ReadonlyArray<Action>;
  readonly facts: ReadonlyArray<Detail>;
  readonly key: string;
  readonly kind: "asks" | "reopening" | "stuck" | "running" | "quiet" | "offer" | "never" | "held" | "waits" | "ready" | "failed" | "finished";
  readonly means: ReadonlyArray<string>;
  readonly name: string;
  readonly opens: "sheet" | "task";
  readonly project: string;
  readonly stands: string;
  readonly suggestion: Suggestion | null;
  readonly technical: ReadonlyArray<Detail>;
  readonly tint: number;
  readonly title: string;
};

/** More stops of one side, in the line's order, and what is left beyond them. */
export type Stops = {
  readonly end: End | null;
  readonly stops: ReadonlyArray<Stop>;
};

/** How much is suggested in one project, without what is put off: a row, and the list it opens. */
export type Suggested = {
  readonly name: string;
  readonly opens: Opens;
  readonly project: string;
  readonly says: string;
  readonly tint: number;
  readonly under: string;
};

/** What a stop's sheet has more where nobody decided the task yet: its whole ``text``, its line breaks in it, ``by`` whom it was made and when, who waits for it (``waiting``, or null, and the ``names``), the times it can be put off for, and ``dismissing`` where that asks what becomes of others, or null. */
export type Suggestion = {
  readonly by: string;
  readonly dismissing: Dismissing | null;
  readonly later: ReadonlyArray<PutOffFor>;
  readonly names: ReadonlyArray<string>;
  readonly text: string;
  readonly waiting: string | null;
};

/** One suggestion in the list, by its stop's ``key``. */
export type SuggestionRow = {
  readonly key: string;
  readonly title: string;
  readonly under: string;
};

/** What is suggested in one project, the longest wait first, and by itself what is put off, the first to come back first; ``away`` counts those, or is null without any. */
export type Suggestions = {
  readonly away: string | null;
  readonly name: string;
  readonly project: string;
  readonly put_off: ReadonlyArray<SuggestionRow>;
  readonly rows: ReadonlyArray<SuggestionRow>;
  readonly says: string;
  readonly tint: number;
  readonly title: string;
};

/**
 * One route, one model or one effort a new task can have.
 *
 * ``value`` is what is sent for it, and null for "As the project has it: Opus". ``more`` is what it means, "Smaller and faster.", or null. ``short`` is how the sheet's one sentence says it, "a new feature", "high effort". ``locked`` says that it asks for the passkey, and ``warning`` what can go wrong with it, or null.
 */
export type TaskPick = {
  readonly locked: boolean;
  readonly more: string | null;
  readonly says: string;
  readonly short: string;
  readonly value: string | null;
  readonly warning: string | null;
};

/** What can be picked of one kind. ``says`` stands above the list. The project's own is first and there once. */
export type TaskPicks = {
  readonly picks: ReadonlyArray<TaskPick>;
  readonly says: string;
};

export const getLines: Route<null, Lines> = { method: "GET", path: "/api/v1/lines" };

export const getLine: Route<null, Project> = { method: "GET", path: "/api/v1/line" };

export const getStops: Route<null, Stops> = { method: "GET", path: "/api/v1/stops" };

export const getStop: Route<null, StopSheet> = { method: "GET", path: "/api/v1/stop" };

export const getSuggestions: Route<null, Suggestions> = { method: "GET", path: "/api/v1/suggestions" };

export const getBudget: Route<null, Budget> = { method: "GET", path: "/api/v1/budget" };

export const getAdding: Route<null, Adding> = { method: "GET", path: "/api/v1/adding" };

export const postAddingPlan: Route<NewTask, AddingPlan> = { method: "POST", path: "/api/v1/adding/plan" };

export const postAddingApply: Route<RunTurn, Added> = { method: "POST", path: "/api/v1/adding/apply" };

export const getAddingAdded: Route<null, Added> = { method: "GET", path: "/api/v1/adding/added" };

export const postAddingSign: Route<RunSignature, Added> = { method: "POST", path: "/api/v1/adding/sign" };

export const postAddingDecline: Route<RunTurn, Added> = { method: "POST", path: "/api/v1/adding/decline" };
