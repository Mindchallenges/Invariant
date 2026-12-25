import { describe, expect, it } from "vitest";
import type { Asked, Conversation, Sent, Task } from "../entities/contract";
import * as made from "./a-task";
import recorded from "./recorded.json";

const { tasks, conversations: talks, sends, sheets } = recorded as unknown as {
  readonly tasks: Readonly<Record<string, Task>>;
  readonly conversations: Readonly<Record<string, Conversation>>;
  readonly sends: Readonly<Record<string, Sent>>;
  readonly sheets: Readonly<Record<string, Asked>>;
};

/** Only what these name of it: the rest of a made-up answer is a test's own to choose. */
const only = <T extends object>(whole: T | null | undefined, ...names: (keyof T)[]) => Object.fromEntries(names.map((name) => [name, whole?.[name]]));

/** What is made up for the tests, beside what the engine said when it was asked for the same. */
describe("a made-up answer says what the engine says", () => {
  const stands = ["says", "short", "tone", "may"] as const;
  it.each<[string, Partial<Conversation>, string]>([
    ["one that calls", made.conversation(), "calls"],
    ["under way", made.BUSY, "under_way"],
    ["a permission", made.ASKS_PERMISSION, "permission"],
  ])("of a conversation: %s", (_name, one, name) => expect(only(one, ...stands)).toEqual(only(talks[name], ...stands)));
  it("of what is asked in one", () => {
    const [one, two] = [talks["permission"]!.asks!, talks["questions"]!];
    expect(only(made.ASKS_QUESTION, "says", "short", "tone", "may")).toEqual(only(two, "says", "short", "tone", "may"));
    expect(only(made.TWO_QUESTIONS, "says", "short", "kind")).toEqual(only(two.asks, "says", "short", "kind"));
    expect(only(made.PERMIT, "says", "short", "kind")).toEqual(only(one, "says", "short", "kind"));
    const known = new Map(one.choices.map(({ says, more }) => [says, more?.replace(sheets["2"]!.adds!, made.ALWAYS.adds!) ?? null]));
    for (const { says, more } of made.PERMIT.choices) expect([says, known.get(says)]).toEqual([says, more]);
    expect(made.READ_ONLY.may?.why_not).toBe(talks["no_way_to_it"]!.may.why_not);
  });
  it("on the sheet of a lasting yes", () => expect(only(made.ALWAYS, "title", "says", "kept", "run")).toEqual(only(sheets["2"], "title", "says", "kept", "run")));
  it.each<[string, Sent, string]>([
    ["held", made.HELD, "held"], ["queued", made.QUEUED, "queued"], ["delivered", made.DELIVERED, "delivered"],
    ["taken back", made.TAKEN_BACK, "cancelled"], ["not confirmed", made.UNSURE, "not_confirmed"],
  ])("of a sending: %s", (_name, one, name) => expect(only(one, "says", "tone", "back", "again")).toEqual(only(sends[name], "says", "tone", "back", "again")));
  it("of one that was not sent, but for the reason", () => {
    const [mine, theirs] = [made.REFUSED, sends["refused"]!];
    expect(only(mine, "tone", "back", "again")).toEqual(only(theirs, "tone", "back", "again"));
    expect(mine.says.split(":")[0]).toBe(theirs.says.split(":")[0]);
  });
  it("of a task, what it asks and the way to it", () => {
    expect(only(made.TASK, "says", "tone", "going")).toEqual(only(tasks["tests_fail"], "says", "tone", "going"));
    expect(only(made.TASK.step, "title", "says")).toEqual(only(tasks["tests_fail"]!.step, "title", "says"));
    expect(only(made.HELD_UP, "says", "tone")).toEqual(only(tasks["stopped"], "says", "tone"));
    expect(only(made.CANNOT_TELL, "says", "tone", "why_not")).toEqual(only(tasks["cannot_tell"], "says", "tone", "why_not"));
    expect(only(made.PERMISSION, "title", "says")).toEqual(only(tasks["asks"]!.answer, "title", "says"));
    expect(made.QUESTION.title).toBe(talks["filed_question"]!.answer!.title);
    expect(made.QUESTION.action.words).toBe(talks["filed_question"]!.answer!.action.words);
  });
  it("of what stops one, and each way past it", () => {
    const known = tasks["stopped"]!.stopped[0]!;
    expect(made.PERMANENT).toEqual(known.follows);
    const mine = made.STOPPED.ways!.open;
    // The line to run is a test's own, and stands only where one is run.
    for (const way of mine) expect({ ...way, line: way.at_mac }).toEqual((({ line, ...theirs }) => ({ ...theirs, line: line !== null }))(known.ways!.open.find(({ id }) => id === way.id)!));
  });
});
