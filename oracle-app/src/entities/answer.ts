/**
 * What a question to the Mac comes back as: the answer, or why there is none.
 *
 * A value, never an exception: every screen must be able to say what is wrong,
 * and nothing may stop asking because one question failed.
 */
export type Problem =
  /** This device's pairing was taken away. */
  | { readonly kind: "unpaired" }
  /** The page now lives at the HTTPS name. */
  | { readonly kind: "moved" }
  /** The Mac answers in another major version than this page speaks. */
  | { readonly kind: "other-version" }
  /** No answer came, or none that can be read. */
  | { readonly kind: "unreached" }
  /** Never sent: it is longer than the Mac would take. */
  | { readonly kind: "too-long" }
  /** The engine refused, in its own words. The status tells "gone" from "not now". */
  | { readonly kind: "refused"; readonly says: string; readonly status: number };

export type Answer<T> =
  /** `age` is how many seconds ago the Mac's read began that it rests on; left out where it rests on none. */
  | { readonly ok: true; readonly data: T; readonly age?: number }
  | { readonly ok: false; readonly problem: Problem };

export function answered<T>(data: T, age: number | null = null): Answer<T> {
  return age === null ? { ok: true, data } : { ok: true, data, age };
}

export function failed(problem: Problem): Answer<never> {
  return { ok: false, problem };
}
