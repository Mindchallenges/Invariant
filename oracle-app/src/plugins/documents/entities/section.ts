import type { NodeRead, PageRead, PartRead } from "./contract";
import { isSaidIn } from "./said";

/** Where a note can stand: a section by its heading, or a need. */
export interface Section {
  /** Every name it has on the page. A note is left on the first. */
  readonly places: readonly string[];
  readonly need: string | null;
  readonly heading: string;
  /** The page's own title: what stands on no section any more is shown there. */
  readonly isTop: boolean;
}

/** Whether what was left on a place stands at this section now; null for one that is gone. */
export const isAt = (section: Section, place: string | null): boolean =>
  place === null ? section.isTop : section.places.includes(place);

export const placesIn = (node: NodeRead): readonly string[] => (node.has["places"] ?? "").split(" ").filter(Boolean);

const INLINE = new Set(["text", "strong", "emphasis", "literal", "superscript", "subscript", "link", "image", "break"]);

/** What a node says, on one line. */
export const plainOf = (node: NodeRead): string => joined(node).replace(/\s+/g, " ").trim();

const joined = ({ kind, text, nodes }: NodeRead): string =>
  kind === "break" ? " " : kind === "image" ? "" : (text ?? nodes.map(joined).join(""));

/** Every node that is no part of a line, in the order they are read. */
function* laid(nodes: readonly NodeRead[]): Generator<NodeRead> {
  for (const node of nodes) {
    if (INLINE.has(node.kind)) continue;
    yield node;
    yield* laid(node.nodes);
  }
}

const nodesOf = (parts: readonly PartRead[]) => laid(parts.flatMap(({ blocks }) => blocks.map(({ node }) => node)));

const isTitle = ({ kind, has }: NodeRead) => kind === "heading" && has["level"] === "1";

/**
 * The page's title as a section. A need the page is about is said by that title and has
 * no heading of its own, so a note on it is left at the title.
 */
export function topOf({ title, contents }: PageRead, parts: readonly PartRead[]): Section {
  const needs = Object.assign({}, ...parts.map((part) => part.needs)) as PartRead["needs"];
  const all = [...nodesOf(parts)];
  const isAbout = ({ kind, has }: NodeRead) => kind === "need" && isSaidIn(title, needs[has["need"] ?? ""]?.title ?? "\n");
  const about = all.find(isAbout);
  const own = all.find(isTitle);
  const named = contents.find(({ depth }) => depth === 1)?.place;
  const places = [...(about ? placesIn(about) : []), ...(own ? placesIn(own) : []), ...(named ? [named] : [])];
  return { places: [...new Set(places)], need: about?.has["need"] ?? null, heading: title, isTop: true };
}

/** What holds text only through what is in it. */
const HOLDERS = new Set(["section", "need", "note", "quote", "list", "footnote"]);

/** The first sentence of a section, or nothing where it begins with a drawing, a table or another heading. */
export function sentenceOf(parts: readonly PartRead[], { places, isTop }: Section, most: number): string {
  const [first] = places;
  let isIn = isTop && first === undefined;
  for (const node of nodesOf(parts)) {
    if (!isIn) {
      isIn = first !== undefined && placesIn(node).includes(first);
      continue;
    }
    if (HOLDERS.has(node.kind)) continue;
    // A line in bold type that stands as a title is none of its sentences.
    if (node.kind === "paragraph" && node.has["title"] !== undefined) continue;
    if (node.kind === "item" && !node.nodes.every(({ kind }) => INLINE.has(kind))) continue;
    if (node.kind !== "paragraph" && node.kind !== "item") return "";
    return shortened(firstOf(plainOf(node)), most);
  }
  return "";
}

function firstOf(text: string): string {
  const [first] = new Intl.Segmenter(undefined, { granularity: "sentence" }).segment(text);
  return first?.segment.trim() ?? "";
}

/** At most so many letters of it, on one line. */
export function shortened(text: string, most: number): string {
  const line = text.replace(/\s+/g, " ").trim();
  return line.length <= most ? line : `${line.slice(0, most - 1).trimEnd()}…`;
}
