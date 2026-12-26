/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/reviews.schema.json 15e43a17ddc90bcf8a73db1cd5124c799e96cfa7fa7c7ad47a3f94353c3178c3
 * oracle-app/scripts/lib/schema.mjs 1455ef915bd3c2d00dd95be15cbdfbf9e3dcb3a8cf91e7f4c7c24cd0ee86f8a8
 */
import type { Route } from "../../../sdk/entities";

/** Some days' landings as one row, which opens in place. The newest is first. */
export type ClearDays = {
  readonly landings: ReadonlyArray<LandingRow>;
  readonly says: string;
  readonly title: string;
};

/** A name and its value, for what is technical. */
export type Detail = {
  readonly name: string;
  readonly value: string;
};

/**
 * What was found by one house rule.
 *
 * ``stands`` is ``back`` for one that was sent back and whose follow-up is not done. ``says`` is what stands under its name, or null. ``found`` is what was found, ``by`` who inspected it, and ``before`` how it stood each time before this one, or null, a sentence each. ``back`` is the key to confirm to send it back, else null, and ``why_not`` then says why.
 */
export type Finding = {
  readonly back: string | null;
  readonly before: string | null;
  readonly by: string;
  readonly found: string;
  readonly rule: string;
  readonly says: string | null;
  readonly stands: "fail" | "pass" | "na" | "back";
  readonly technical: ReadonlyArray<Detail>;
  readonly title: string;
  readonly why_not: string | null;
};

/** Findings that stand alike. ``shown`` are drawn, the rest behind ``more``, or null. */
export type Findings = {
  readonly findings: ReadonlyArray<Finding>;
  readonly id: "fail" | "pass" | "na";
  readonly more: string | null;
  readonly shown: number;
  readonly title: string;
};

/**
 * The landings of the last days: what is worth a look by name, the rest counted.
 *
 * ``says`` is the first line, whatever could be read. ``shown`` of ``worth`` are drawn and the rest stand behind ``more``, which is null where there is no rest. ``notes`` are what the numbers leave out and which project could not be read, and ``kept`` is for how long landings are kept, or null where nothing could be read. ``technical`` is why.
 */
export type Inspections = {
  readonly clear: ReadonlyArray<ClearDays>;
  readonly kept: string | null;
  readonly more: string | null;
  readonly notes: ReadonlyArray<string>;
  readonly says: string;
  readonly shown: number;
  readonly technical: ReadonlyArray<Detail>;
  readonly worth: ReadonlyArray<WorthALook>;
};

/** One landing. ``says`` is the first line and ``passes`` what let it land beside its inspection, or what was sent back of it, a sentence each. ``counts`` is how many stand how, ``sends`` what sending one back does, and ``most`` the letters the note may have. ``notes`` are what is missing in it. */
export type Landing = {
  readonly at: number;
  readonly counts: ReadonlyArray<string>;
  readonly groups: ReadonlyArray<Findings>;
  readonly landing: string;
  readonly most: number;
  readonly name: string;
  readonly notes: ReadonlyArray<string>;
  readonly passes: ReadonlyArray<string>;
  readonly project: string;
  readonly says: string;
  readonly sends: string;
  readonly technical: ReadonlyArray<Detail>;
  readonly tint: number;
  readonly title: string;
};

/** A landing with nothing to look at, in the row of its days. */
export type LandingRow = {
  readonly at: number;
  readonly landing: string;
  readonly name: string;
  readonly project: string;
  readonly says: string;
  readonly tint: number;
  readonly title: string;
};

/** A landing that stands out: ``why`` in a few words, ``more`` in a sentence or two. */
export type WorthALook = {
  readonly at: number;
  readonly landing: string;
  readonly more: string;
  readonly name: string;
  readonly project: string;
  readonly tint: number;
  readonly title: string;
  readonly why: string;
};

export const getInspections: Route<null, Inspections> = { method: "GET", path: "/api/v1/inspections" };

export const getLanding: Route<null, Landing> = { method: "GET", path: "/api/v1/landing" };
