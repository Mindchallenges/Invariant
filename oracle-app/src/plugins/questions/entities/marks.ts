/** A place on a picture, in parts of its width and its height. So a drawing is
 * the same on every screen, and on the picture that is sent. */
export type Place = readonly [x: number, y: number];

export type Mark =
  | { readonly kind: "line"; readonly points: readonly Place[] }
  /** Words around their middle. */
  | { readonly kind: "words"; readonly text: string; readonly at: Place };

/** What is drawn on a picture, in the order it was drawn. */
export type Marks = readonly Mark[];

export const NONE: Marks = [];

/** Nearer than this is the same place: a finger that rests draws no thousand points. */
const NEAR = 0.002;

export const isDrawn = (marks: Marks): boolean => marks.length > 0;

/** A new line begins here. */
export const begun = (marks: Marks, at: Place): Marks => [...marks, { kind: "line", points: [at] }];

/** The last line goes on to here. */
export function extended(marks: Marks, to: Place): Marks {
  const last = marks.at(-1);
  if (last?.kind !== "line") return marks;
  const [x, y] = last.points.at(-1) ?? to;
  if (Math.hypot(to[0] - x, to[1] - y) < NEAR) return marks;
  return [...marks.slice(0, -1), { ...last, points: [...last.points, to] }];
}

/** The words in the middle of the picture, from where they can be moved. */
export function withWords(marks: Marks, text: string): Marks {
  const said = text.trim();
  return said === "" ? marks : [...marks, { kind: "words", text: said, at: [0.5, 0.5] }];
}

const inside = (part: number) => Math.min(1, Math.max(0, part));

/** The last words moved, and never off the picture. */
export function moved(marks: Marks, right: number, down: number): Marks {
  const last = marks.findLastIndex((mark) => mark.kind === "words");
  return marks.map((mark, n) =>
    n === last && mark.kind === "words"
      ? { ...mark, at: [inside(mark.at[0] + right), inside(mark.at[1] + down)] }
      : mark,
  );
}

/** Without what was drawn last. */
export const undone = (marks: Marks): Marks => marks.slice(0, -1);
