/** The marks of a stop. Each has a shape of its own, so that none is told by its colour alone. */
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

/** The rail beside a mark: thick through what is finished, thin through what is to come. */
export type Rail = "thick" | "thin" | "none";
