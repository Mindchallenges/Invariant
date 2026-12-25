/** A stretch of a line: a word with every mark that belongs to it, or what stands between two. */
export interface Piece {
  readonly text: string;
  readonly isWord: boolean;
}

/** A line in its words. Together they are the line again, letter for letter. */
export const piecesOf = (line: string): readonly Piece[] =>
  line
    .split(/(\s+)/)
    .map((text, at) => ({ text, isWord: at % 2 === 0 }))
    .filter(({ text }) => text !== "");
