/** What is typed about one request and not sent: the note of a no, and a text for each other way by its id. */
export interface Draft {
  readonly note: string;
  readonly more: Readonly<Record<string, string>>;
}

export const NOTHING: Draft = { note: "", more: {} };

/** @param way the way it is typed to, or null for the note */
export const written = (draft: Draft, way: string | null, text: string): Draft =>
  way === null ? { ...draft, note: text } : { ...draft, more: { ...draft.more, [way]: text } };

/** What is sent of it: null where nothing is said. */
export const saidIn = (draft: Draft, way: string | null): string | null =>
  (way === null ? draft.note : (draft.more[way] ?? "")).trim() || null;

/** Every text there is something in. */
export const textsOf = ({ note, more }: Draft): readonly string[] =>
  [note, ...Object.values(more)].filter((text) => text.trim() !== "");

export const isTouched = (draft: Draft): boolean => textsOf(draft).length > 0;

/** As it is kept over a reload; null where there is nothing to keep. */
export const textOf = (draft: Draft): string | null => (isTouched(draft) ? JSON.stringify(draft) : null);

const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === "object" && value !== null;

/** What was kept, or nothing: an older page may have kept it otherwise. */
export function draftOf(text: string | null): Draft {
  try {
    const kept: unknown = JSON.parse(text ?? "null");
    if (isRecord(kept) && typeof kept["note"] === "string" && isRecord(kept["more"])) return kept as unknown as Draft;
  } catch {
    // Not ours, or cut off: it begins anew.
  }
  return NOTHING;
}
