import type {
  BlockChange,
  BlockRead,
  Books,
  Leaf,
  NeedRead,
  NodeRead,
  PageRead,
  PartRead,
  View,
} from "../entities/contract";

/** A made-up library, for the tests of the documents' plug-in. */
export const node = (kind: string, inside: string | readonly NodeRead[] = [], has: Record<string, string> = {}): NodeRead =>
  typeof inside === "string" ? { kind, text: inside, has, nodes: [] } : { kind, text: null, has, nodes: inside };

export const paragraph = (text: string, has: Record<string, string> = {}) => node("paragraph", text, has);

export const block = (of: NodeRead, more: Partial<BlockRead> = {}): BlockRead => ({
  node: of,
  changes: [],
  mark: "m",
  place: of.has["places"]?.split(" ")[0] ?? null,
  section: null,
  ...more,
});

export const change = (kind: BlockChange["kind"], at: number[] = [], gone: NodeRead | null = null): BlockChange => ({
  kind,
  at,
  node: gone,
});

export const part = (number: number, blocks: BlockRead[], more: Partial<PartRead> = {}): PartRead => ({
  number,
  blocks,
  needs: {},
  ending: [],
  ...more,
});

export const leaf = (page: string, more: Partial<Leaf> = {}): Leaf => ({
  page,
  title: page,
  depth: 1,
  part: null,
  loose: false,
  ...more,
});

export const need = (id: string, more: Partial<NeedRead> = {}): NeedRead => ({
  id,
  word: "Decision",
  title: "One bill",
  status: "accepted",
  fields: [],
  links: [],
  ...more,
});

export const page = (more: Partial<PageRead> = {}): PageRead => ({
  project: "billing",
  name: "Billing",
  tint: 0,
  page: "bill",
  over: "Billing, decisions",
  title: "One bill a month",
  line: "Accepted. Last changed yesterday.",
  asked: "No calls for you here.",
  edition: "e1",
  contents: [],
  before: null,
  after: null,
  parts: 1,
  shown: part(0, [block(paragraph("The first words."))]),
  older: null,
  missing: null,
  view: null,
  draft: null,
  ...more,
});

export const books = (more: Partial<Books> = {}): Books => ({
  asked: "No calls for you here.",
  searching: "Search both projects",
  searchable: true,
  fresh: [],
  more: null,
  books: [],
  ...more,
});

export const view = (more: Partial<View> = {}): View => ({
  question: "what-a-decision-changes",
  title: "What this decision changes",
  says: "The two parts this decision changes. Tap one.",
  subject: { id: "DEC_1", title: "One bill", shape: "decision", page: "bill", place: "DEC_1" },
  groups: [{ id: "g", title: "Parts", tint: 1 }],
  parts: [
    { id: "C_1", title: "Bills", shape: "component", group: "g", says: "2 of the 3 points in this decision touch it.", weight: 2, page: "parts", place: "C_1", near: ["C_2"], drawn: true },
    { id: "C_2", title: "Dates", shape: "screen", group: "g", says: "1 of the 3 points in this decision touches it.", weight: 1, page: "parts", place: "C_2", near: [], drawn: true },
    { id: "C_3", title: "Letters", shape: "box", group: "g", says: "1 of the 3 points in this decision touches it.", weight: 1, page: "parts", place: "C_3", near: [], drawn: true },
  ],
  folded: [],
  more: null,
  ...more,
});
