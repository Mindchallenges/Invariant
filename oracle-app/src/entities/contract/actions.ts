/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/actions.schema.json b6e482ec92eb2234b2c6767d78012371653b40fdae8cf19312fbb7ce24afecdf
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

/** An action that runs or ran. ``ok`` is null until it is done, and ``why`` is the reason of a failure, or null. ``over`` says whose it is, "Billing, Invoice export", and is null where it is about no task. */
export type Job = {
  readonly headline: string;
  readonly id: string;
  readonly line: string;
  readonly ok: boolean | null;
  readonly output: string;
  readonly over: string | null;
  readonly state: "running" | "done";
  readonly why: string | null;
};

export const getConfirm: Route<null, Confirm> = { method: "GET", path: "/api/v1/confirm" };

export const postAct: Route<Act, Job> = { method: "POST", path: "/api/v1/act" };

export const getJob: Route<null, Job> = { method: "GET", path: "/api/v1/job" };
