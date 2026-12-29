import { describe, expect, it } from "vitest";
import { aQuestion } from "../tests/a-question";
import { WORDS, aloud, wordsOfFault, wordsOfPicture, wordsOfSpeaking } from "./words";

const says = { kind: "refused" as const, says: "No.", status: 409 };
const kinds = ["unpaired", "moved", "other-version", "unreached", "too-long"] as const;

describe("the words of a question", () => {
  it("say of each thing that was not sent why, and that nothing is lost", () => {
    const ofAnswer = [...kinds, "not-arrived" as const, "not-looked" as const].map((kind) => wordsOfFault({ what: "answer", why: { kind } }));
    expect(new Set(ofAnswer).size).toBe(5);
    expect(ofAnswer.every((one) => /nothing was sent|still here/i.test(one))).toBe(true);
    const silent = (["answer", "ask", "later"] as const).map((what) => wordsOfFault({ what, why: { kind: "not-arrived" } }));
    expect(new Set(silent).size).toBe(3);
    expect(wordsOfFault({ what: "ask", why: says })).toBe("No.");
  });
  it("say why a picture is not to be had", () => {
    const all = [says, ...(["not-read", "gone", "not-made", "too-long", "unreached"] as const).map((kind) => ({ kind }))];
    expect(new Set(all.map(wordsOfPicture)).size).toBe(6);
  });
  it("have a sentence for every way that speaking can fail", () => {
    const own = (["refused", "missing", "unable", "interrupted", "unreadable", "unreached"] as const).map((kind) => wordsOfSpeaking({ kind }));
    expect(new Set(own).size).toBe(6);
    expect(wordsOfSpeaking({ kind: "nothing", says: "Nothing was heard." })).toBe("Nothing was heard.");
  });
  it("read a question in its own language, and add nothing in one they do not know", () => {
    const speaking = (language: string) => ({ can: true, why_not: null, language });
    expect(aloud(aQuestion({ speaking: speaking("de-DE") })).at(-1)).toMatch(/^Der Agent empfiehlt: Smaller\. /);
    expect(aloud(aQuestion({ speaking: speaking("fr") }))).toEqual([
      "How should the finished tasks be drawn?",
      "1: Smaller.",
      "2: As large as the others.",
    ]);
    const open = { helps: "A name.", example: "", answer: "Timeline", why: "It is short" };
    expect(aloud(aQuestion({ choices: [], open })).at(-1)).toBe("The agent would write: Timeline. It is short.");
  });
  it("count the lines of a drawing", () => {
    expect(WORDS.canvas("A", 1, [])).toBe("A. Your drawing on it: 1 line.");
    expect(WORDS.canvas("A", 2, ["b", "c"])).toBe("A. Your drawing on it: 2 lines. Your words on it: b, c.");
  });
});
