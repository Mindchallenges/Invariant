/**
 * The envelope of every answer under `/api/v1` (ADR-045 D2, I4).
 *
 * App and engine ship together, so they can disagree in one place only: a page
 * left open over an update. `build` and `boot` are how it notices.
 */
export const API_MAJOR = 1;

/** Which engine answered: the app it serves, and since when it runs. */
export interface Origin {
  readonly api: number;
  readonly build: string;
  readonly boot: string;
}

/** `age` is how many seconds ago the read began that the data rests on, or null. */
export type Envelope = Origin & ({ readonly data: unknown; readonly age: number | null } | { readonly error: string });

/** What came over the wire as an envelope, or null where it is none. */
export function opened(raw: unknown): Envelope | null {
  if (typeof raw !== "object" || raw === null) return null;
  const { api, build, boot, data, error, age } = raw as Record<string, unknown>;
  if (typeof api !== "number" || typeof build !== "string" || typeof boot !== "string") return null;
  if (typeof error === "string") return { api, build, boot, error };
  if (data === undefined) return null;
  return { api, build, boot, data, age: typeof age === "number" && age >= 0 ? age : null };
}
