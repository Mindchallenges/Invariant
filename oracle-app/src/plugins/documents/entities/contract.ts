/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/documents.schema.json 8bb89b5990caa19f980d84167497c5e1ac1c80c67f4dd1bdd4edc98ae2b76d2f
 * oracle-app/scripts/lib/schema.mjs 1455ef915bd3c2d00dd95be15cbdfbf9e3dcb3a8cf91e7f4c7c24cd0ee86f8a8
 */
import type { Bytes, Route } from "../../../sdk/entities";

/**
 * A change in a block of a draft.
 *
 * ``at`` leads to the node: the number of a node in the block, then of one in that; empty for the block itself. ``gone`` stands for what the draft took away: ``node`` is it, and it is shown before the node ``at`` leads to, or after the last where there is none.
 */
export type BlockChange = {
  readonly at: ReadonlyArray<number>;
  readonly kind: "new" | "changed" | "gone";
  readonly node: NodeRead | null;
};

/** One block of a page. ``place`` is what it can be reached by and ``section`` the place of the section it stands in, each or null. */
export type BlockRead = {
  readonly changes: ReadonlyArray<BlockChange>;
  readonly mark: string;
  readonly node: NodeRead;
  readonly place: string | null;
  readonly section: string | null;
};

/** One project's documents: how many pages, what they are and what changed lately, or null. ``why`` says why they cannot be read, else null. */
export type Book = {
  readonly lately: string | null;
  readonly name: string;
  readonly pages: number;
  readonly project: string;
  readonly says: string;
  readonly tint: number;
  readonly title: string;
  readonly why: string | null;
};

/** Every page of one project's documents, in reading order. */
export type BookPages = {
  readonly leaves: ReadonlyArray<Leaf>;
  readonly name: string;
  readonly project: string;
  readonly tint: number;
  readonly title: string;
};

/**
 * The library's first screen.
 *
 * ``searching`` stands in the search field, or says why nothing can be searched where ``searchable`` is false. ``more`` says how many pages more are new, or null.
 */
export type Books = {
  readonly asked: string;
  readonly books: ReadonlyArray<Book>;
  readonly fresh: ReadonlyArray<Fresh>;
  readonly more: string | null;
  readonly searchable: boolean;
  readonly searching: string;
};

/** A name and its value, for what is technical. */
export type Detail = {
  readonly name: string;
  readonly value: string;
};

/** A task that changes this page. ``why`` says why its draft cannot be shown, or not the newest, else null; ``showing`` that this answer is the draft. */
export type Draft = {
  readonly says: string;
  readonly session: string;
  readonly showing: boolean;
  readonly task: string;
  readonly why: string | null;
};

/** A line of a page's own table of contents; ``part`` is where it leads. */
export type Entry = {
  readonly depth: number;
  readonly part: number;
  readonly place: string | null;
  readonly title: string;
};

/** A group shown as one box, since all the parts are too many to draw. */
export type Folded = {
  readonly count: number;
  readonly group: string;
  readonly says: string;
};

/** A page that is not as it was at the last look: what changed on it, in a few words, and when, or null. */
export type Fresh = {
  readonly name: string;
  readonly page: string;
  readonly project: string;
  readonly tint: number;
  readonly title: string;
  readonly what: string;
  readonly when: number | null;
};

/** A page with what was typed, by its best place: the need or the section it is in, each or null. ``named``: it is what was typed, by its name. */
export type Hit = {
  readonly heading: string;
  readonly named: boolean;
  readonly need: string | null;
  readonly page: string;
  readonly pieces: ReadonlyArray<Piece>;
  readonly place: string | null;
  readonly places: number;
  readonly title: string;
};

/** A row of what was found: one page, or a book with several, which opens in place. ``says`` counts its places. */
export type HitRow = {
  readonly hits: ReadonlyArray<Hit>;
  readonly name: string;
  readonly project: string;
  readonly says: string;
  readonly tint: number;
  readonly title: string;
};

/** What was found, in one sentence and in rows. ``why`` says why nothing could be searched, else null. */
export type Hits = {
  readonly rows: ReadonlyArray<HitRow>;
  readonly says: string;
  readonly why: string | null;
};

/** A page in its book: how deep it lies, 0 for the front, and the caption it stands under, or null. ``loose``: no table of contents names it. */
export type Leaf = {
  readonly depth: number;
  readonly loose: boolean;
  readonly page: string;
  readonly part: string | null;
  readonly title: string;
};

/** A page was open and in front for a while, in this edition. */
export type Looked = {
  readonly edition: string;
  readonly page: string;
  readonly project: string;
};

/** A need another leads to: its title, and the page it is on, or null where these documents do not hold it. */
export type NeedLink = {
  readonly id: string;
  readonly page: string | null;
  readonly title: string;
};

/** The needs one leads to by one kind of link, whose name is in words. */
export type NeedLinks = {
  readonly name: string;
  readonly to: ReadonlyArray<NeedLink>;
};

/** What is said above a need's text: the word the project calls it by, its title, how it stands, or null, its own fields and where it leads. */
export type NeedRead = {
  readonly fields: ReadonlyArray<Detail>;
  readonly id: string;
  readonly links: ReadonlyArray<NeedLinks>;
  readonly status: string | null;
  readonly title: string;
  readonly word: string;
};

/**
 * One thing on a page: a text, or what it holds, never both.
 *
 * ``kind`` is one of the reader's kinds and ``has`` what that kind may have, all of it text. A kind that is not known is shown by its text.
 */
export type NodeRead = {
  readonly has: Readonly<Record<string, string>>;
  readonly kind: string;
  readonly nodes: ReadonlyArray<NodeRead>;
  readonly text: string | null;
};

/**
 * A note of the user's on a section, and what became of it.
 *
 * ``place`` is where it stands now, null where its section is gone. ``says`` is how it stands, whole. ``may`` is what can be done with it, and ``opens`` the task its sentence speaks of, on the line, or null. ``open``: something may still happen to it by itself.
 */
export type Note = {
  readonly at: number;
  readonly heading: string;
  readonly id: string;
  readonly item: NoteItem | null;
  readonly may: ReadonlyArray<"change" | "take_back" | "try">;
  readonly open: boolean;
  readonly opens: Opens | null;
  readonly place: string | null;
  readonly quote: string;
  readonly says: string;
  readonly tone: "plain" | "warn";
  readonly words: string;
};

/** An agent that can be written to from this page now, by its task's title. */
export type NoteAgent = {
  readonly session: string;
  readonly title: string;
};

/** What is done with a note: other words, taken back, or tried again. ``words`` is there for ``change`` alone. */
export type NoteChanged = {
  readonly do: "change" | "take_back" | "try";
  readonly id: string;
  readonly words: string | null;
};

/** The item of the backlog a note became, or that covers it. */
export type NoteItem = {
  readonly id: string;
  readonly title: string;
};

/** What came of it. ``refused`` says why nothing was kept, and ``marks`` are the words that caused it, as they were typed; else ``note`` is it, or null once it was taken back. */
export type NoteKept = {
  readonly marks: ReadonlyArray<string>;
  readonly note: Note | null;
  readonly refused: string | null;
};

/** A note to keep. ``once`` is made when the sheet opens, so sending it again is the same note. ``need`` is the need it stands on, or null. */
export type NoteSent = {
  readonly heading: string;
  readonly need: string | null;
  readonly once: string;
  readonly page: string;
  readonly place: string | null;
  readonly project: string;
  readonly quote: string;
  readonly words: string;
};

/** A note for the agent of one task. It is one message and none of the backlog's. ``once`` is as in ``NoteSent``. */
export type NoteTold = {
  readonly heading: string;
  readonly once: string;
  readonly page: string;
  readonly place: string | null;
  readonly project: string;
  readonly quote: string;
  readonly session: string;
  readonly words: string;
};

/** Taking a message back, while it has not gone out; ``id`` is the sending's. */
export type NoteUntold = {
  readonly id: string;
};

/**
 * The notes on one page, in the order they are shown, and what a new one becomes.
 *
 * ``asked`` is the page's first line as they have it: what they ask of the user, or that nothing is asked. ``becomes`` stands under the field; where it is null no note can be kept, and ``why_not`` says why. ``most`` and ``most_quoted`` are letters. ``agents`` are those a note can go to instead, the one that changes this page first; where there is none, ``why_no_agent`` says why, or is null where nobody is at work.
 */
export type Notes = {
  readonly agents: ReadonlyArray<NoteAgent>;
  readonly asked: string;
  readonly becomes: string | null;
  readonly most: number;
  readonly most_quoted: number;
  readonly notes: ReadonlyArray<Note>;
  readonly told: ReadonlyArray<Told>;
  readonly why_no_agent: string | null;
  readonly why_not: string | null;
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

/**
 * A page's head and one part of it: the one the place asked for is in, else the first.
 *
 * ``over`` is the project and the part of the book, ``line`` how the page stands and when it changed. ``edition`` is to be sent with every further part. ``older`` says why this is not the newest, ``missing`` that something cannot be shown; ``view`` is the need whose drawing belongs to the page. Each of these is null where there is nothing to say.
 */
export type PageRead = {
  readonly after: Leaf | null;
  readonly asked: string;
  readonly before: Leaf | null;
  readonly contents: ReadonlyArray<Entry>;
  readonly draft: Draft | null;
  readonly edition: string;
  readonly line: string;
  readonly missing: string | null;
  readonly name: string;
  readonly older: string | null;
  readonly over: string;
  readonly page: string;
  readonly parts: number;
  readonly project: string;
  readonly shown: PartRead;
  readonly tint: number;
  readonly title: string;
  readonly view: string | null;
};

/**
 * A run of a page's blocks, ``number`` counted from 0.
 *
 * ``needs`` are the heads of the needs drawn in it, by id, those that are gone too. ``ending`` is what a draft took away after the page's last block.
 */
export type PartRead = {
  readonly blocks: ReadonlyArray<BlockRead>;
  readonly ending: ReadonlyArray<NodeRead>;
  readonly needs: Readonly<Record<string, NeedRead>>;
  readonly number: number;
};

/** A run of a page's own words, found or around what was found. */
export type Piece = {
  readonly found: boolean;
  readonly text: string;
};

/**
 * What was sent from this device, and what became of it.
 *
 * ``of`` is the conversation it went to, where it is followed. ``text`` is what is typed there, the Mac's own sentence of a choice with it, and stands in the answer to the sending alone: the Mac keeps none, so a read has null. ``until`` is when it can no longer be undone, or null. ``back`` are the words of the button that takes it back, or null, and ``again`` says that it may be sent anew.
 */
export type Sent = {
  readonly again: boolean;
  readonly back: string | null;
  readonly id: string;
  readonly kind: "message" | "interrupt" | "question" | "permission";
  readonly of: string;
  readonly says: string;
  readonly state: "held" | "queued" | "due" | "typed" | "delivered" | "not_confirmed" | "refused" | "cancelled" | "dropped";
  readonly text: string | null;
  readonly tone: "plain" | "warn" | "bad";
  readonly until: number | null;
};

/** A task whose design is on this page. ``says`` is how it stands, and ``opens`` shows it on its line. */
export type TaskBehind = {
  readonly key: string;
  readonly opens: Opens;
  readonly says: string;
  readonly title: string;
};

/** The tasks behind a page, what is open first. ``more`` says how many there are beyond the first ``shown``, or is null. */
export type TasksBehind = {
  readonly more: string | null;
  readonly shown: number;
  readonly tasks: ReadonlyArray<TaskBehind>;
};

/** What was sent to an agent from this page, and what became of it. What it said is kept by nobody once it was typed. */
export type Told = {
  readonly heading: string;
  readonly place: string | null;
  readonly sent: Sent;
};

/**
 * What a need is linked with, to be drawn and to be listed.
 *
 * ``groups`` are all of them; ``parts`` those to be listed, each with whether it is ``drawn`` too, and ``folded`` the groups to be opened instead. ``more`` says how many are drawn where not all are, or null.
 */
export type View = {
  readonly folded: ReadonlyArray<Folded>;
  readonly groups: ReadonlyArray<ViewGroup>;
  readonly more: string | null;
  readonly parts: ReadonlyArray<ViewPart>;
  readonly question: "what-a-decision-changes" | "what-shaped-a-part";
  readonly says: string;
  readonly subject: ViewSubject;
  readonly title: string;
};

/** Parts that are described in one place; ``tint`` is 1 to 3. */
export type ViewGroup = {
  readonly id: string;
  readonly tint: number;
  readonly title: string;
};

/** One part, its sentence, how heavy it is, the parts next to it, and whether it has a box in the drawing or stands in the list alone. */
export type ViewPart = {
  readonly drawn: boolean;
  readonly group: string;
  readonly id: string;
  readonly near: ReadonlyArray<string>;
  readonly page: string;
  readonly place: string;
  readonly says: string;
  readonly shape: "component" | "decision" | "requirement" | "screen" | "box";
  readonly title: string;
  readonly weight: number;
};

/** The need a view is about. */
export type ViewSubject = {
  readonly id: string;
  readonly page: string;
  readonly place: string;
  readonly shape: "component" | "decision" | "requirement" | "screen" | "box";
  readonly title: string;
};

export const getDocuments: Route<null, Books> = { method: "GET", path: "/api/v1/documents" };

export const getDocumentsBook: Route<null, BookPages> = { method: "GET", path: "/api/v1/documents/book" };

export const getDocumentsPage: Route<null, PageRead> = { method: "GET", path: "/api/v1/documents/page" };

export const getDocumentsPart: Route<null, PartRead> = { method: "GET", path: "/api/v1/documents/part" };

export const getDocumentsPicture: Route<null, Bytes> = { method: "GET", path: "/api/v1/documents/picture" };

export const getDocumentsSearch: Route<null, Hits> = { method: "GET", path: "/api/v1/documents/search" };

export const getDocumentsView: Route<null, View> = { method: "GET", path: "/api/v1/documents/view" };

export const postDocumentsLooked: Route<Looked, null> = { method: "POST", path: "/api/v1/documents/looked" };

export const getDocumentsTasks: Route<null, TasksBehind> = { method: "GET", path: "/api/v1/documents/tasks" };

export const getNotes: Route<null, Notes> = { method: "GET", path: "/api/v1/notes" };

export const postNotes: Route<NoteSent, NoteKept> = { method: "POST", path: "/api/v1/notes" };

export const postNotesChange: Route<NoteChanged, NoteKept> = { method: "POST", path: "/api/v1/notes/change" };

export const postNotesTell: Route<NoteTold, Sent> = { method: "POST", path: "/api/v1/notes/tell" };

export const postNotesUntell: Route<NoteUntold, Sent> = { method: "POST", path: "/api/v1/notes/untell" };
