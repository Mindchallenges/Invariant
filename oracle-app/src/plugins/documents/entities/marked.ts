import type { BlockChange, NodeRead, PartRead } from "./contract";

export type MarkKind = BlockChange["kind"];

/** A node of a page as it is drawn: with what a draft did to it. */
export interface Shown {
  readonly node: NodeRead;
  readonly nodes: readonly Shown[];
  readonly mark: MarkKind | null;
  /** The last of a run with one mark: the words about the run stand under it. */
  readonly ends: boolean;
}

/** A block of a page, with what the draft took away before it. */
export interface ShownBlock {
  /** Its number in its part. */
  readonly number: number;
  readonly shown: readonly Shown[];
}

/**
 * A node with the changes put where they belong. `at` of a change leads there by
 * numbers; what is gone stands before the node its way leads to, or after the
 * last where there is none (documents.py, `BlockChange`).
 */
function drawn(node: NodeRead, changes: readonly BlockChange[], mark: MarkKind | null): Shown {
  const own = changes.find(({ at, kind }) => at.length === 0 && kind !== "gone");
  const inside = changes.filter(({ at }) => at.length > 0);
  const nodes = node.nodes.flatMap((child, number) => {
    const here = inside.filter(({ at }) => at[0] === number);
    return withGone(child, here.map(further));
  });
  const after = inside.filter(({ at }) => (at[0] ?? 0) >= node.nodes.length);
  return { node, nodes: withEnds([...nodes, ...goneOf(after)]), mark: mark ?? own?.kind ?? null, ends: false };
}

const further = (change: BlockChange): BlockChange => ({ ...change, at: change.at.slice(1) });

const goneOf = (changes: readonly BlockChange[]): Shown[] =>
  changes.flatMap(({ kind, node }) => (kind === "gone" && node !== null ? [drawn(node, [], "gone")] : []));

function withGone(node: NodeRead, changes: readonly BlockChange[]): Shown[] {
  return [...goneOf(changes.filter(({ at }) => at.length === 0)), drawn(node, changes, null)];
}

function withEnds(row: readonly Shown[]): Shown[] {
  return row.map((one, at) =>
    one.mark !== null && row[at + 1]?.mark !== one.mark ? { ...one, ends: true } : one,
  );
}

/** Every block of a part; what went after the page's last block is one more. */
export function blocksOf(part: PartRead): readonly ShownBlock[] {
  const blocks = part.blocks.map(({ node, changes }) => withGone(node, changes));
  if (part.ending.length > 0) blocks.push(part.ending.map((node) => drawn(node, [], "gone")));
  const row = withEnds(blocks.flat());
  let from = 0;
  return blocks.map((block, number) => {
    const shown = row.slice(from, from + block.length);
    from += block.length;
    return { number, shown };
  });
}
