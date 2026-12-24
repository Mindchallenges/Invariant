/**
 * Where the boxes of a view stand (ADR-045 I23): numbers in, numbers out.
 *
 * The subject is on top, the groups under it, as many beside each other as makes
 * the drawing shortest, and in each group its boxes in rows, heaviest first. A
 * layout library would answer how to untangle a net. These views have none, and
 * the same view must look the same every time.
 */
export interface Point {
  readonly x: number;
  readonly y: number;
}

export interface Box extends Point {
  readonly id: string;
  /** `x` and `y` are its middle. */
  readonly width: number;
  readonly height: number;
  /** Its words, a line each. */
  readonly lines: readonly string[];
}

export type Measure = (text: string) => number;

export interface PartToPlace {
  readonly id: string;
  readonly title: string;
}

export interface GroupToPlace extends PartToPlace {
  readonly parts: readonly PartToPlace[];
}

export interface ToPlace {
  readonly width: number;
  /** The size of its type; a line and the least width of a box follow from it. */
  readonly type: number;
  readonly subject: PartToPlace;
  readonly groups: readonly GroupToPlace[];
  /** How wide a text is, by the typeface it is drawn in. */
  readonly measure: Measure;
  /** The same for a title, which is bolder. */
  readonly measureTitle: Measure;
}

export interface Placed {
  readonly width: number;
  readonly height: number;
  readonly subject: Box;
  readonly groups: readonly Box[];
  readonly parts: readonly Box[];
  /** One line a group, from the subject to its frame. */
  readonly lines: readonly (readonly Point[])[];
}

export const PLACING = {
  /** Between two boxes, and from a frame's edge to them. */
  gap: 8,
  /** From one row of frames to the next, where the lines run. */
  between: 28,
  padding: 12,
  /** The least a box is high: a finger's size. */
  least: 44,
  subject: 460,
  mostLines: 4,
} as const;
const { gap, between, padding, least } = PLACING;

export const lineOf = (type: number): number => Math.round((type * 4) / 3);
/** The least a box is wide before the row takes fewer: some fifteen letters. */
const narrowOf = (type: number) => type * 9;

/** Breaks where a reader would: between words, and after the signs inside a name. */
export function broken(text: string, width: number, measure: Measure): string[] {
  const lines: string[] = [];
  let now = "";
  for (let piece of text.match(/\s+|[^\s/_.-]+[/_.-]*|[/_.-]+/g) ?? []) {
    if (measure((now + piece).trimEnd()) <= width) {
      now += piece;
      continue;
    }
    if (now.trim() !== "") lines.push(now.trim());
    piece = piece.trimStart();
    while (measure(piece) > width && piece.length > 1) {
      let most = piece.length - 1;
      while (most > 1 && measure(piece.slice(0, most)) > width) most -= 1;
      lines.push(piece.slice(0, most));
      piece = piece.slice(most);
    }
    now = piece;
  }
  if (now.trim() !== "") lines.push(now.trim());
  if (lines.length <= PLACING.mostLines) return lines;
  return [...lines.slice(0, PLACING.mostLines - 1), `${lines[PLACING.mostLines - 1]}…`];
}

const highOf = (lines: readonly string[], type: number) => Math.max(least, lines.length * lineOf(type) + 2 * padding);

/** One frame with its boxes, from its own top left corner. */
function framed(group: GroupToPlace, width: number, { type, measure, measureTitle }: ToPlace) {
  const inner = width - 2 * gap;
  const beside = Math.max(1, Math.min(group.parts.length, Math.floor((inner + gap) / (narrowOf(type) + gap))));
  const wide = (inner - (beside - 1) * gap) / beside;
  const title = broken(group.title, inner - 2 * gap, measureTitle);
  // A frame with nothing in it is a box itself: a group to be opened.
  let y = group.parts.length === 0 ? highOf(title, type) : title.length * lineOf(type) + 2 * gap;
  const parts: Box[] = [];
  for (let from = 0; from < group.parts.length; from += beside) {
    const row = group.parts.slice(from, from + beside).map((part) => ({
      id: part.id,
      lines: broken(part.title, wide - 2 * padding, measure),
    }));
    const height = Math.max(...row.map(({ lines }) => highOf(lines, type)));
    for (const [at, one] of row.entries()) {
      parts.push({ ...one, width: wide, height, x: gap + at * (wide + gap) + wide / 2, y: y + height / 2 });
    }
    y += height + gap;
  }
  return { id: group.id, title, parts, height: y };
}

function arranged(asked: ToPlace, beside: number) {
  const { width, groups } = asked;
  const rows = Math.ceil(groups.length / beside);
  // Where frames stand under each other, the lines pass at the left.
  const gutter = rows > 1 ? gap * 2 : 0;
  const wide = (width - gutter - (beside - 1) * gap) / beside;
  const frames = groups.map((group) => framed(group, wide, asked));
  const heights = Array.from({ length: rows }, (_, row) =>
    Math.max(...frames.slice(row * beside, (row + 1) * beside).map(({ height }) => height)),
  );
  return { beside, gutter, wide, frames, heights, height: heights.reduce((sum, one) => sum + one + between, 0) };
}

export function placed(asked: ToPlace): Placed {
  const { width, type, groups, measureTitle } = asked;
  const wide = Math.min(width, PLACING.subject);
  const said = broken(asked.subject.title, wide - 2 * padding, measureTitle);
  const subject: Box = {
    id: asked.subject.id,
    lines: said,
    width: Math.min(wide, Math.max(narrowOf(type), ...said.map((text) => measureTitle(text) + 2 * padding))),
    height: highOf(said, type),
    x: width / 2,
    y: highOf(said, type) / 2,
  };
  const most = Math.max(1, Math.min(groups.length, Math.floor((width + gap) / (narrowOf(type) + 3 * gap))));
  const best = Array.from({ length: most }, (_, at) => arranged(asked, at + 1)).reduce((one, other) =>
    other.height <= one.height ? other : one,
  );
  const boxes: Box[] = [];
  const parts: Box[] = [];
  const lines: Point[][] = [];
  const from = { x: subject.x, y: subject.height };
  let top = subject.height + between;
  for (const [row, height] of best.heights.entries()) {
    for (const [at, frame] of best.frames.slice(row * best.beside, (row + 1) * best.beside).entries()) {
      const left = best.gutter + at * (best.wide + gap);
      const x = left + best.wide / 2;
      boxes.push({ id: frame.id, lines: frame.title, x, y: top + height / 2, width: best.wide, height });
      parts.push(...frame.parts.map((part) => ({ ...part, x: part.x + left, y: part.y + top })));
      const [first, bus] = [from.y + between / 2, top - between / 2];
      const way = row === 0 ? [] : [{ x: 1, y: first }, { x: 1, y: bus }];
      lines.push([from, { x: from.x, y: first }, ...way, { x, y: bus }, { x, y: top }]);
    }
    top += height + between;
  }
  return { width, height: top - between, subject, groups: boxes, parts, lines };
}

/** What a finger at a point means: a box, a group that is one, or nothing. */
export function boxAt({ parts, groups }: Placed, { x, y }: Point): string | null {
  const under = (box: Box) => Math.abs(box.x - x) <= box.width / 2 && Math.abs(box.y - y) <= box.height / 2;
  return (parts.length > 0 ? parts : groups).find(under)?.id ?? null;
}
