import type { ElementDefinition, StylesheetJson } from "cytoscape";
import type { PageLook } from "../../../sdk";
import type { View, ViewPart } from "../entities/contract";
import { PLACING, lineOf, type Box, type Placed, type Point, type ToPlace, placed } from "../entities/placing";

/** The size of the letters in a drawing, by its name in the tokens. */
const LETTERS = "type-second-line-most";

/** Room at the drawing's edge for half the width of a line. */
export const EDGE = 1;

export type Measures = Pick<ToPlace, "measure" | "measureTitle" | "type">;

/** Waits for the typeface: a box is as wide as its words. */
export async function measuresOf({ family, pixels }: PageLook): Promise<Measures> {
  const type = pixels(LETTERS);
  const [plain, bold] = [`${type}px ${family}`, `bold ${type}px ${family}`];
  // A browser without them measures with what it draws with.
  await Promise.all([plain, bold].map((font) => document.fonts?.load(font).catch(() => [])));
  const pen = document.createElement("canvas").getContext("2d");
  const by = (font: string) => (text: string) => {
    if (pen === null) return text.length * type;
    pen.font = font;
    return pen.measureText(text).width;
  };
  return { type, measure: by(plain), measureTitle: by(bold) };
}

/** The places of a view's boxes, in the width there is. */
export function placeView(view: View, width: number, measures: Measures): Placed {
  const isFolded = view.folded.length > 0;
  const titles = new Map(view.folded.map(({ group, says }) => [group, says]));
  return placed({
    width: width - 2 * EDGE,
    ...measures,
    subject: { id: view.subject.id, title: view.subject.title },
    groups: view.groups
      .map(({ id, title }) => ({
        id,
        title: titles.get(id) ?? title,
        parts: view.parts.filter(({ group, drawn }) => drawn && group === id).map((part) => ({ id: part.id, title: part.title })),
      }))
      .filter(({ id, parts }) => (isFolded ? titles.has(id) : parts.length > 0)),
  });
}

/**
 * Archviz's shape for each type of element (design/archviz): shape says the
 * type. A decision is a tag: its point is as long as the box's padding, so that
 * it never cuts into the words, which the library's own tag does.
 */
const SHAPES: Readonly<Record<ViewPart["shape"], string>> = {
  component: "round-rectangle",
  decision: "polygon",
  requirement: "rectangle",
  screen: "bottom-round-rectangle",
  box: "rectangle",
};

const tagOf = (width: number): string => {
  const neck = 1 - (2 * PLACING.padding) / width;
  return `-1 -1 ${neck} -1 1 0 ${neck} 1 -1 1`;
};

const boxed = (box: Box, kind: string, data: Record<string, unknown> = {}): ElementDefinition => ({
  data: { id: `${kind} ${box.id}`, kind, of: box.id, label: box.lines.join("\n"), width: box.width, height: box.height, tag: tagOf(box.width), ...data },
  position: { x: box.x, y: box.y },
});

const joint = ({ x, y }: Point, id: string): ElementDefinition => ({ data: { id, kind: "joint" }, position: { x, y } });

/** Everything Cytoscape.js draws; every place is given, so it works out none. */
export function elementsOf(view: View, at: Placed): ElementDefinition[] {
  const tints = new Map(view.groups.map(({ id, tint }) => [id, tint]));
  const parts = new Map(view.parts.map((part) => [part.id, part]));
  const lines = at.lines.flatMap((line, number) => [
    ...line.map((point, step) => joint(point, `line ${number} ${step}`)),
    ...line.slice(1).map((_, step) => ({
      data: { id: `way ${number} ${step}`, source: `line ${number} ${step}`, target: `line ${number} ${step + 1}` },
    })),
  ]);
  const frame = at.parts.length > 0 ? "frame" : "folded";
  return [
    ...at.groups.map((box) => boxed(box, frame, { tint: tints.get(box.id) })),
    ...lines,
    ...at.parts.map((box) => {
      const part = parts.get(box.id);
      return boxed(box, "part", { tint: tints.get(part?.group ?? ""), shape: SHAPES[part?.shape ?? "box"] });
    }),
    boxed(at.subject, "subject"),
  ];
}

/** Colour says the group, shape the type, and what is picked has an outline of its own. */
export function styleOf({ colour, family, pixels }: PageLook): StylesheetJson {
  const type = pixels(LETTERS);
  const words = {
    color: colour("ink"),
    "font-family": family,
    "font-size": type,
    label: "data(label)",
    "line-height": lineOf(type) / type / 1.2,
    "text-halign": "center" as const,
    "text-valign": "center" as const,
    "text-wrap": "wrap" as const,
    "text-max-width": "9999px",
  };
  const tints = [1, 2, 3].flatMap((tint) => [
    {
      selector: `node[tint = ${tint}]`,
      style: { "background-color": colour(`group-${tint}`), "border-color": colour(`group-${tint}`) },
    },
    { selector: `node[tint = ${tint}][kind = "frame"]`, style: { color: colour(`group-${tint}`) } },
  ]);
  return [
    { selector: "node", style: { ...words, width: "data(width)", height: "data(height)", "border-width": 1.5 } },
    { selector: 'node[kind = "joint"]', style: { width: 1, height: 1, opacity: 0, label: "" } },
    ...tints,
    {
      selector: 'node[kind = "frame"]',
      style: { shape: "round-rectangle", "corner-radius": "12", "background-opacity": 0.07, "font-weight": "bold", "text-valign": "top" as const, "text-margin-y": lineOf(type) + PLACING.gap },
    },
    { selector: 'node[kind = "folded"]', style: { shape: "round-rectangle", "background-opacity": 0.18 } },
    { selector: "node[shape]", style: { shape: "data(shape)" as never, "background-opacity": 0.18, "shape-polygon-points": "data(tag)" as never } },
    {
      selector: 'node[kind = "subject"]',
      style: { shape: "round-rectangle", "background-color": colour("main"), "background-opacity": 1, "border-width": 0, color: colour("main-ink"), "font-weight": "bold" },
    },
    { selector: "edge", style: { width: 1.5, "line-color": colour("dim"), "curve-style": "straight", "line-cap": "square" } },
    { selector: ".away", style: { opacity: 0.35 } },
    { selector: ".picked", style: { "border-width": 3, "border-color": colour("pick") } },
  ] as StylesheetJson;
}
