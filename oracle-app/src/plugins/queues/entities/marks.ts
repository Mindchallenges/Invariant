import type { Stop } from "./contract";

/** The marks there are. Each has a shape of its own, so that none is told by its colour alone. */
export type Mark =
  | "disc"
  | "diamond"
  | "hub"
  | "hub-dimmed"
  | "call"
  | "ring"
  | "ring-dashed"
  | "ring-dotted"
  | "ring-still"
  | "square"
  | "count";

export interface Look {
  readonly mark: Mark;
  /** Its title is bold: it is under way, or the user is needed. */
  readonly strong: boolean;
  /** The colour of the line that says how it stands. */
  readonly tone: "dim" | "warn" | "bad";
  /** It is the step the line is at. */
  readonly current: boolean;
}

const look = (mark: Mark, more: Partial<Look> = {}): Look => ({ mark, strong: false, tone: "dim", current: false, ...more });

/**
 * How each kind of stop looks (oracle-app/line.rst, "A stop"). The one place
 * that knows a kind: a new one is a new entry, and nothing else tests one.
 */
export const LOOKS: Readonly<Record<Stop["kind"], Look>> = {
  finished: look("disc"),
  failed: look("diamond", { tone: "bad" }),
  running: look("hub", { strong: true, current: true }),
  reopening: look("hub-dimmed", { strong: true }),
  asks: look("call", { strong: true, tone: "warn" }),
  stuck: look("square", { strong: true, tone: "bad" }),
  never: look("square", { strong: true, tone: "bad" }),
  held: look("square", { strong: true, tone: "bad" }),
  quiet: look("ring-still"),
  ready: look("ring"),
  waits: look("ring-dashed"),
  offer: look("ring-dotted"),
};
