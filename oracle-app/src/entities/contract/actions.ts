/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/actions.schema.json d1e62ab7f368be36b68ad8288deda07c899b1ba3b0d5dd22b791a0b90b3c917f
 * oracle-app/scripts/lib/schema.mjs 1455ef915bd3c2d00dd95be15cbdfbf9e3dcb3a8cf91e7f4c7c24cd0ee86f8a8
 */
import type { Route } from "../route";

/** The yes to one confirm. */
export type Act = {
  readonly key: string;
  readonly nonce: string;
};

/**
 * What a tap is about to do, before it is done.
 *
 * ``ends`` is what it closes or deletes. ``run`` holds the words of the button, or null where it may not run, and ``refused`` then says why. ``nonce`` is good for one run, until ``expires``, in seconds since 1970.
 */
export type Confirm = {
  readonly ends: ReadonlyArray<string>;
  readonly expires: number | null;
  readonly key: string;
  readonly nonce: string | null;
  readonly place: string;
  readonly refused: string | null;
  readonly run: string | null;
  readonly sentence: string;
  readonly technical: ReadonlyArray<Detail>;
  readonly title: string;
};

/** A name and its value, for what is technical. */
export type Detail = {
  readonly name: string;
  readonly value: string;
};

/** An action that runs or ran. ``ok`` is null until it is done, and ``why`` is the reason of a failure, or null. */
export type Job = {
  readonly headline: string;
  readonly id: string;
  readonly line: string;
  readonly ok: boolean | null;
  readonly output: string;
  readonly state: "running" | "done";
  readonly why: string | null;
};

export const getConfirm: Route<null, Confirm> = { method: "GET", path: "/api/v1/confirm" };

export const postAct: Route<Act, Job> = { method: "POST", path: "/api/v1/act" };

export const getJob: Route<null, Job> = { method: "GET", path: "/api/v1/job" };
