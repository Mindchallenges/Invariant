import type { Leaf } from "./contract";

/** The pages of a book that stand under one caption; none for those before the first. */
export interface Chapter {
  readonly title: string | null;
  readonly leaves: readonly Leaf[];
}

export function chaptersOf(leaves: readonly Leaf[]): readonly Chapter[] {
  const chapters: { title: string | null; leaves: Leaf[] }[] = [];
  for (const leaf of leaves) {
    const last = chapters.at(-1);
    if (last !== undefined && last.title === leaf.part) last.leaves.push(leaf);
    else chapters.push({ title: leaf.part, leaves: [leaf] });
  }
  return chapters;
}
