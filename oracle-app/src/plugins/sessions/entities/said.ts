/** A stretch of a line. A link is the text it had: nothing in a reply can be tapped. */
export type Span =
  | { readonly kind: "text" | "code"; readonly text: string }
  | { readonly kind: "bold"; readonly spans: readonly Span[] };

export interface Item {
  readonly spans: readonly Span[];
  /** The lists that stand under it. */
  readonly under: readonly List[];
}

export interface List {
  readonly kind: "list";
  readonly ordered: boolean;
  /** What an ordered one begins to count from. */
  readonly from: number;
  readonly items: readonly Item[];
}

export type Block =
  | { readonly kind: "paragraph" | "heading"; readonly spans: readonly Span[] }
  | { readonly kind: "code"; readonly text: string }
  | List;

const FENCE = /^ {0,3}(```|~~~)/;
const HEADING = /^#{1,6} +(\S.*)$/;
const ITEM = /^( *)([-*+]|\d{1,9}[.)]) +(\S.*)$/;

/** Each part ends at the first mark that could end it, so a long text without any is read once and not again and again. */
const MARKED = /`([^`\n]+)`|\*\*([^*\s][^*\n]*)\*\*|(?<!!)\[([^[\]\n]+)\]\(([^()\s]+)\)/g;

/** The marks of one line that are read: code, bold, and a link as its text. All else stays as it is written. */
function spansOf(text: string): readonly Span[] {
  const spans: Span[] = [];
  const add = (span: Span) => {
    const last = spans.at(-1);
    if (span.kind === "text" && last?.kind === "text") spans[spans.length - 1] = { kind: "text", text: last.text + span.text };
    else if (span.kind === "bold" || span.text !== "") spans.push(span);
  };
  let at = 0;
  for (const found of text.matchAll(MARKED)) {
    const [whole, code, stars, link] = found;
    add({ kind: "text", text: text.slice(at, found.index) });
    at = found.index + whole.length;
    if (code !== undefined) add({ kind: "code", text: code });
    else if (link !== undefined) for (const span of spansOf(link)) add(span);
    else add({ kind: "bold", spans: spansOf(stars ?? "") });
  }
  add({ kind: "text", text: text.slice(at) });
  return spans;
}

/** One line that begins an item, and those that go on with it. */
interface Entry {
  readonly depth: number;
  readonly mark: string;
  text: string;
}

const isOrdered = (mark: string) => /^\d/.test(mark);

/** Entries next to each other as lists: what stands further in belongs to the entry before it. */
function listsOf(entries: readonly Entry[]): readonly List[] {
  const lists: { kind: "list"; ordered: boolean; from: number; items: Item[] }[] = [];
  for (let at = 0; at < entries.length; ) {
    const { depth, mark, text } = entries[at]!;
    let end = at + 1;
    while (end < entries.length && entries[end]!.depth > depth) end += 1;
    const ordered = isOrdered(mark);
    if (lists.at(-1)?.ordered !== ordered) lists.push({ kind: "list", ordered, from: ordered ? Number.parseInt(mark, 10) : 1, items: [] });
    lists.at(-1)!.items.push({ spans: spansOf(text), under: listsOf(entries.slice(at + 1, end)) });
    at = end;
  }
  return lists;
}

/** Deeper than this a list is drawn as deep as this. */
const DEEPEST = 6;

/**
 * An agent's reply as a tree of what the app can draw: paragraphs, headings, lists,
 * code, bold. It is text and never markup, and what is not known stands there as it
 * was written.
 */
export function blocksOf(said: string): readonly Block[] {
  const blocks: Block[] = [];
  const lines = said.replace(/\r\n?/g, "\n").split("\n");
  let paragraph: string[] = [];
  let entries: Entry[] = [];
  /** How far in each list stands that is open now. */
  let depths: number[] = [];

  const close = () => {
    if (paragraph.length > 0) blocks.push({ kind: "paragraph", spans: spansOf(paragraph.join("\n")) });
    if (entries.length > 0) blocks.push(...listsOf(entries));
    [paragraph, entries, depths] = [[], [], []];
  };

  for (let at = 0; at < lines.length; at += 1) {
    const line = lines[at]!;
    const fence = FENCE.exec(line)?.[1];
    if (fence !== undefined) {
      close();
      const code: string[] = [];
      for (at += 1; at < lines.length && !lines[at]!.trimStart().startsWith(fence); at += 1) code.push(lines[at]!);
      blocks.push({ kind: "code", text: code.join("\n") });
      continue;
    }
    const item = ITEM.exec(line);
    if (item !== null) {
      if (paragraph.length > 0) close();
      const [, space = "", mark = "", text = ""] = item;
      while (depths.length > 0 && depths.at(-1)! >= space.length) depths.pop();
      entries.push({ depth: Math.min(depths.length, DEEPEST), mark, text });
      depths.push(space.length);
      continue;
    }
    const heading = HEADING.exec(line)?.[1];
    if (heading !== undefined) {
      close();
      blocks.push({ kind: "heading", spans: spansOf(heading.replace(/ +#+ *$/, "")) });
      continue;
    }
    if (line.trim() === "") {
      // Between two items there may be an empty line; what follows says whether the list goes on.
      if (paragraph.length > 0) close();
      if (entries.length > 0 && !ITEM.test(lines[at + 1] ?? "")) close();
      continue;
    }
    const last = entries.at(-1);
    if (last !== undefined && line.startsWith(" ")) last.text += `\n${line.trim()}`;
    else {
      if (entries.length > 0) close();
      paragraph.push(line);
    }
  }
  close();
  return blocks;
}
