/** What is typed on a note's sheet, and what it is about. It outlives the sheet and a reload. */
export interface Draft {
  /** Its name for the backlog, made as the sheet opens: sent twice, it is one note. */
  readonly once: string;
  /** Its name as a message, by which that is one message. */
  readonly onceTold: string;
  /** The note whose words these are to become; null for a new one. */
  readonly note: string | null;
  /** The message that did not go out and is sent again with it. */
  readonly again: string | null;
  readonly project: string;
  readonly page: string;
  readonly place: string | null;
  readonly need: string | null;
  readonly heading: string;
  readonly quote: string;
  readonly words: string;
}

/** A message that was sent: the Mac does not keep what it said. */
export interface Sending {
  readonly id: string;
  readonly project: string;
  readonly page: string;
  /** What it said, until it has arrived. */
  readonly draft: Draft | null;
  /** It was sent again, so it is not shown any more. */
  readonly isReplaced: boolean;
}

export interface Keeping {
  readonly drafts: readonly Draft[];
  /** The draft whose sheet is open, by its name. */
  readonly open: string | null;
  readonly sendings: readonly Sending[];
}

/** Enough for whatever is half written, and little to read at each start. */
const MOST = 20;
const NOTHING: Keeping = { drafts: [], open: null, sendings: [] };

type Fields = Readonly<Record<string, unknown>>;
const isText = (value: unknown) => typeof value === "string";
const isFields = (value: unknown): value is Fields => typeof value === "object" && value !== null;

const isDraft = (value: unknown): value is Draft =>
  isFields(value) &&
  ["once", "onceTold", "project", "page", "heading", "quote", "words"].every((name) => isText(value[name])) &&
  ["note", "again", "place", "need"].every((name) => value[name] === null || isText(value[name]));

const isSending = (value: unknown): value is Sending =>
  isFields(value) && ["id", "project", "page"].every((name) => isText(value[name])) && (value["draft"] === null || isDraft(value["draft"]));

/** What was kept, or nothing: an older page may have kept it otherwise. */
export function keepingOf(text: string | null): Keeping {
  try {
    const kept: unknown = JSON.parse(text ?? "null");
    if (!isFields(kept)) return NOTHING;
    const { drafts, open, sendings } = kept;
    if (!Array.isArray(drafts) || !Array.isArray(sendings)) return NOTHING;
    return { drafts: drafts.filter(isDraft), open: typeof open === "string" ? open : null, sendings: sendings.filter(isSending) };
  } catch {
    // Not ours, or cut off: it begins anew.
    return NOTHING;
  }
}

export function textOf({ drafts, open, sendings }: Keeping): string | null {
  if (drafts.length === 0 && sendings.length === 0) return null;
  return JSON.stringify({ drafts: drafts.slice(-MOST), open, sendings: sendings.slice(-MOST) });
}
