import { describe, expect, it } from "vitest";
import { piecesOf } from "./worded";

describe("a text in pieces", () => {
  it("has each place of a word marked, and is the text again when put together", () => {
    const pieces = piecesOf("Ask Ada 😀, and Ada.", ["Ada"]);
    expect(pieces).toEqual([
      { text: "Ask ", marked: false },
      { text: "Ada", marked: true },
      { text: " 😀, and ", marked: false },
      { text: "Ada", marked: true },
      { text: ".", marked: false },
    ]);
    expect(pieces.map(({ text }) => text).join("")).toBe("Ask Ada 😀, and Ada.");
  });
  it("takes the longer of two words that begin alike, and a sign for what it is", () => {
    expect(piecesOf("a.b a.b.c axb", ["a.b", "a.b.c"]).filter(({ marked }) => marked)).toEqual([
      { text: "a.b", marked: true },
      { text: "a.b.c", marked: true },
    ]);
  });
  it("marks nothing where there is nothing to mark", () => {
    expect(piecesOf("Ada", [])).toEqual([{ text: "Ada", marked: false }]);
    expect(piecesOf("Ada", [""])).toEqual([{ text: "Ada", marked: false }]);
    expect(piecesOf("", ["Ada"])).toEqual([]);
  });
});
