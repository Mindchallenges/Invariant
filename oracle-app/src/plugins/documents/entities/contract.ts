/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/documents.schema.json d81891855ee170dc9a412bfdbffd58b0d4c891015f135334c09e708273b769ed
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
