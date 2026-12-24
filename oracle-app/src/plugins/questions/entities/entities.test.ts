import { describe, expect, it } from "vitest";
import { aQuestion, anAnswer } from "../tests/a-question";
import { EMPTY, canSend, draftOf, givenOf, isSame, isTouched, textOf } from "./draft";
import { addressOfFile } from "./question";
import { NONE, begun, extended, isDrawn, moved, undone, withWords } from "./marks";
import { RATE, createPause, loudnessOf, wavOf } from "./sound";

describe("what is not sent yet", () => {
  it("is found again as it was written down", () => {
    const draft = { ...EMPTY, choices: [2], words: "In grey.", asking: "Why?", files: [{ file: "f", kind: "photo" as const }] };
    expect(draftOf(textOf(draft))).toEqual(draft);
  });
  it.each([null, "", "{", "3", "null", '{"choices":"1","words":4,"files":[{"file":1},7],"asking":null}', '{"files":[{"file":"f","kind":"song"}]}'])(
    "is empty where what was kept is no such thing: %s",
    (text) => expect(draftOf(text)).toEqual(EMPTY),
  );
  it("may be sent once there is a choice, a word or a picture", () => {
    expect([EMPTY, { ...EMPTY, words: " \n" }, { ...EMPTY, asking: "Why?" }].map(canSend)).toEqual([false, false, false]);
    expect(canSend({ ...EMPTY, choices: [1] })).toBe(true);
    expect(canSend({ ...EMPTY, words: "x" })).toBe(true);
    expect(canSend({ ...EMPTY, files: [{ file: "f", kind: "photo" }] })).toBe(true);
    expect([EMPTY, { ...EMPTY, asking: "W" }].map(isTouched)).toEqual([false, true]);
  });
  it("sends only choices there are, in order, and no space around the words", () => {
    const draft = { ...EMPTY, choices: [2, 7, 1], words: " In grey. " };
    expect(givenOf(draft, aQuestion())).toEqual({ choices: [1, 2], words: "In grey.", files: [] });
  });
  it("is the same as an answer that says the same", () => {
    const given = { choices: [1, 2], words: "In grey.", files: ["f"] };
    expect(isSame(given, anAnswer({ choices: [2, 1], words: "In grey.", files: ["f"] }))).toBe(true);
    expect(isSame(given, anAnswer({ choices: [1], words: "In grey.", files: ["f"] }))).toBe(false);
    expect(isSame(given, anAnswer({ choices: [1, 2], words: "In red.", files: ["f"] }))).toBe(false);
    expect(isSame(given, null)).toBe(false);
  });
});

describe("what is drawn on a picture", () => {
  it("is lines and words in parts of the picture, and the last one comes off first", () => {
    const line = extended(extended(begun(NONE, [0.1, 0.1]), [0.2, 0.1]), [0.2, 0.1001]);
    expect(line).toEqual([{ kind: "line", points: [[0.1, 0.1], [0.2, 0.1]] }]);
    const both = withWords(line, "  bigger ");
    expect(both[1]).toEqual({ kind: "words", text: "bigger", at: [0.5, 0.5] });
    expect(undone(both)).toEqual(line);
    expect(undone(NONE)).toEqual(NONE);
    expect([isDrawn(NONE), isDrawn(both)]).toEqual([false, true]);
  });
  it("moves the last words, and no further than the picture", () => {
    const both = begun(withWords(NONE, "bigger"), [0, 0]);
    expect(moved(both, 0.1, -0.2)[0]).toEqual({ kind: "words", text: "bigger", at: [0.6, 0.3] });
    expect(moved(both, 3, -3)[0]).toMatchObject({ at: [1, 0] });
    const line = begun(NONE, [0, 0]);
    expect(moved(line, 0.1, 0.1)).toEqual(line);
  });
  it("takes no empty words, and nothing to go on from where no line was begun", () => {
    expect(withWords(NONE, "  ")).toEqual(NONE);
    expect(extended(NONE, [0, 0])).toEqual(NONE);
    expect(extended(withWords(NONE, "a"), [0, 0])).toHaveLength(1);
  });
});

describe("a sound", () => {
  it("is plain: one channel, 16 bits, 16000 a second", () => {
    const wav = new DataView(wavOf(new Float32Array([0, 1, -1, 2, 0.5])));
    const word = (at: number) => String.fromCharCode(...[0, 1, 2, 3].map((n) => wav.getUint8(at + n)));
    expect([word(0), word(8), word(12), word(36)]).toEqual(["RIFF", "WAVE", "fmt ", "data"]);
    expect(wav.byteLength).toBe(54);
    expect(wav.getUint32(4, true)).toBe(46);
    expect([wav.getUint16(20, true), wav.getUint16(22, true), wav.getUint32(24, true)]).toEqual([1, 1, RATE]);
    expect([wav.getUint32(28, true), wav.getUint16(32, true), wav.getUint16(34, true)]).toEqual([32_000, 2, 16]);
    expect(wav.getUint32(40, true)).toBe(10);
    expect([0, 1, 2, 3, 4].map((n) => wav.getInt16(44 + 2 * n, true))).toEqual([0, 32767, -32768, 32767, 16384]);
  });
  it("is over after a pause, once something was said", () => {
    const pause = createPause();
    expect([0, 5000].map((at) => pause.isOver(0, at))).toEqual([false, false]);
    expect(pause.isOver(0.2, 5100)).toBe(false);
    expect(pause.isOver(0, 6000)).toBe(false);
    expect(pause.isOver(0, 6200)).toBe(true);
  });
  it("is as loud as its samples are", () => {
    expect(loudnessOf(new Float32Array([0.5, -0.5]))).toBeCloseTo(0.5);
    expect(loudnessOf(new Float32Array())).toBe(0);
  });
});

it("has an address for each of its files", () => {
  expect(addressOfFile("q1", "a b")).toBe("/api/v1/questions/q1/files/a%20b");
});
