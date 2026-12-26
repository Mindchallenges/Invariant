/** A run of a text, and whether it is one of the words that are looked for in it. */
export interface Worded {
  readonly text: string;
  readonly marked: boolean;
}

const plainly = (word: string) => word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** A text in pieces: each place one of the words stands is a piece of its own. Together they are the text. */
export function piecesOf(text: string, words: readonly string[]): readonly Worded[] {
  // The longer first, or a word would hide one that begins with it.
  const sought = words.filter((word) => word !== "").sort((one, other) => other.length - one.length);
  if (sought.length === 0) return text === "" ? [] : [{ text, marked: false }];
  return text
    .split(new RegExp(`(${sought.map(plainly).join("|")})`))
    .map((piece, at) => ({ text: piece, marked: at % 2 === 1 }))
    .filter((piece) => piece.text !== "");
}
