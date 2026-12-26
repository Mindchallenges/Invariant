import { beforeEach, describe, expect, it } from "vitest";
import { createHandKept } from "../../../../tests/a-host";
import { createHandClock, settled } from "../../../../tests/hand-clock";
import type { Answer, Reader, Sender } from "../../../sdk/use-cases";
import { AGENT, UNREACHED, good, kept, note, notes, refused, sent, task, tasks, told } from "../tests/a-notebook";
import type { Notes } from "../entities/contract";
import type { Section } from "../entities/section";
import { createBehind, createNotes } from "./notes";
import { createNoting } from "./noting";

const TOKENS: Section = { places: ["tokens"], need: null, heading: "Tokens", isTop: false };
const KEYS: Section = { places: ["keys"], need: "D_1", heading: "Keys", isTop: false };

/** A Mac moved by hand, and what the sheet and the notes make of it. */
function aDesk(typed = createHandKept()) {
  const clock = createHandClock();
  const posts: { to: string; body: Record<string, unknown> }[] = [];
  const mac = {
    notes: good(notes()) as Answer<unknown> | Promise<Answer<unknown>>,
    reads: 0,
    posted: [] as (Answer<unknown> | Promise<Answer<unknown>>)[],
    isFront: true,
  };
  const reader = { read: async () => ((mac.reads += 1), mac.notes) } as Reader;
  const sender = {
    send: async ({ path }: { path: string }, body: Record<string, unknown>) => {
      posts.push({ to: path.replace("/api/v1/", ""), body });
      return mac.posted.shift() ?? UNREACHED;
    },
  } as unknown as Sender;
  let names = 0;
  const of = { project: "billing", page: "bill", reader, clock, front: { is: () => mac.isFront } };
  const here = createNotes({ ...of, sender });
  const make = (page = "bill") => createNoting({ project: "billing", page, sender, kept: typed, notes: here, name: () => `n${(names += 1)}` });
  return { mac, clock, posts, typed, of, notes: here, noting: make(), make };
}

let desk: ReturnType<typeof aDesk>;
const start = async (first: Partial<Notes> = {}) => {
  desk.mac.notes = good(notes(first));
  desk.noting.start();
  desk.notes.start();
  await settled();
};
beforeEach(() => {
  desk = aDesk();
});

describe("reading the notes", () => {
  it("looks again each minute, sooner while one is on its way, and never while nobody sees the page", async () => {
    await start();
    await desk.clock.pass(59_000);
    expect(desk.mac.reads).toBe(1);
    desk.mac.notes = good(notes({ notes: [note("a")] }));
    await desk.clock.pass(1000);
    expect(desk.mac.reads).toBe(2);
    await desk.clock.pass(10_000);
    expect(desk.mac.reads).toBe(3);
    desk.mac.isFront = false;
    await desk.clock.pass(60_000);
    expect(desk.mac.reads).toBe(3);
    desk.notes.stop();
    await desk.clock.pass(600_000);
    await desk.notes.wake();
    expect(desk.mac.reads).toBe(3);
  });
  it("keeps what was read while nobody answers, and says it where they cannot be read", async () => {
    await start({ notes: [note("a")] });
    desk.mac.notes = UNREACHED;
    await desk.notes.wake();
    expect(desk.notes.state()).toMatchObject({ data: { notes: [{ id: "a" }] }, refused: null });
    desk.mac.notes = refused("Your notes cannot be read now. None of them is lost.", 503);
    await desk.clock.pass(5000);
    expect(desk.notes.state().refused).toMatchObject({ status: 503 });
    desk.mac.notes = good(notes());
    await desk.clock.pass(10_000);
    expect(desk.notes.state().refused).toBeNull();
  });
  it("lets no older answer take away what was done meanwhile", async () => {
    await start();
    let late: (answer: Answer<unknown>) => void = () => undefined;
    desk.mac.notes = new Promise((done) => (late = done));
    void desk.notes.wake();
    desk.mac.notes = new Promise(() => undefined);
    desk.notes.put(note("a"));
    late(good(notes()));
    await settled();
    expect(desk.notes.state().data?.notes).toHaveLength(1);
  });
  it("reads the tasks behind the page too", async () => {
    desk.mac.notes = good(tasks([task("a")]));
    const behind = createBehind(desk.of);
    behind.start();
    await settled();
    expect(behind.state().data?.tasks).toHaveLength(1);
    await desk.clock.pass(60_000);
    expect(desk.mac.reads).toBe(2);
  });
});

describe("private text", () => {
  const SECRET = "correct-horse-battery";
  const refuse = async () => {
    await start({ agents: [AGENT] });
    desk.noting.open(TOKENS, "");
    desk.noting.write(`The key is ${SECRET}, change it.`);
    desk.mac.posted = [good({ note: null, refused: "There is private text in it.", marks: [SECRET] })];
    await desk.noting.keep();
  };
  it("stays in the field, and nowhere that outlives the page", async () => {
    await refuse();
    expect(desk.noting.state().draft?.words).toBe(`The key is ${SECRET}, change it.`);
    expect(desk.typed.read()).not.toContain(SECRET);
    desk.noting.write(`The key is ${SECRET}, change it soon.`);
    expect(desk.noting.state().draft?.words).toContain(SECRET);
    expect(desk.typed.read()).not.toContain(SECRET);
    expect(desk.make().state().draft?.words).toBe("The key is , change it soon.");
    desk.noting.shut();
    expect(desk.typed.read()).not.toContain(SECRET);
  });
  it("is not kept with what went to an agent either", async () => {
    await refuse();
    desk.mac.posted = [good(sent("held"))];
    desk.mac.notes = good(notes({ agents: [AGENT], told: [told(sent("held"))] }));
    await desk.noting.tell(AGENT.session);
    expect(desk.typed.read()).toContain("The key is , change it.");
    expect(desk.typed.read()).not.toContain(SECRET);
  });
});

describe("something done to a note", () => {
  it("is done once however often it is tapped, and shows at once", async () => {
    await start({ notes: [note("a", { may: ["change", "try", "take_back"] })] });
    desk.mac.posted = [kept(note("a", { says: "Kept." }))];
    const [first, second] = [desk.notes.act("a", "try"), desk.notes.act("a", "try")];
    expect(desk.notes.state().doing).toBe("a");
    desk.mac.notes = new Promise(() => undefined);
    expect([await first, await second]).toEqual([true, false]);
    expect(desk.posts).toEqual([{ to: "notes/change", body: { id: "a", do: "try", words: null } }]);
    expect(desk.notes.state()).toMatchObject({ doing: null, data: { notes: [{ says: "Kept." }] } });
  });
  it("is gone once it was taken back", async () => {
    await start({ notes: [note("a"), note("b")] });
    desk.mac.posted = [kept(null)];
    desk.mac.notes = new Promise(() => undefined);
    await desk.notes.act("a", "take_back");
    expect(desk.notes.state().data?.notes.map(({ id }) => id)).toEqual(["b"]);
  });
  it("says why not, looks again, and lets go of that with the look after", async () => {
    await start({ notes: [note("a")] });
    desk.mac.posted = [refused("An agent is sorting it now, so it cannot be taken back.")];
    desk.mac.notes = good(notes({ notes: [note("a", { may: [], says: "An agent is sorting it now." })] }));
    expect(await desk.notes.act("a", "take_back")).toBe(false);
    await settled();
    expect(desk.notes.state()).toMatchObject({ fault: { id: "a" }, data: { notes: [{ may: [] }] } });
    await desk.clock.pass(10_000);
    expect(desk.notes.state().fault).toBeNull();
  });
});

describe("a note that is written", () => {
  const write = async (words = "It is not said what happens.") => {
    await start();
    desk.noting.open(TOKENS, "A token opens one door.");
    desk.noting.write(words);
  };
  it("is kept with where it stands, and is typed no more", async () => {
    await write("  It is not said.  ");
    desk.mac.posted = [kept(note("a", { words: "It is not said." }))];
    await desk.noting.keep();
    expect(desk.posts).toEqual([
      { to: "notes", body: { once: "n1", project: "billing", page: "bill", need: null, place: "tokens", heading: "Tokens", quote: "A token opens one door.", words: "It is not said." } },
    ]);
    expect(desk.noting.state()).toMatchObject({ draft: null, doing: null, left: { place: "tokens", told: null } });
    expect(desk.typed.read()).toBeNull();
  });
  it("is one note at a second tap, and takes no letter while it is on its way", async () => {
    await write();
    let come: (answer: Answer<unknown>) => void = () => undefined;
    desk.mac.posted = [new Promise((done) => (come = done))];
    const first = desk.noting.keep();
    await desk.noting.keep();
    await desk.noting.tell(AGENT.session);
    desk.noting.write("other");
    expect(desk.noting.state()).toMatchObject({ doing: "keep", draft: { words: "It is not said what happens." } });
    come(kept(note("a", { words: "It is not said what happens." })));
    await first;
    expect(desk.posts).toHaveLength(1);
  });
  it("is the same note when it is sent again after nobody answered", async () => {
    await write("One");
    await desk.noting.keep();
    expect(desk.noting.state()).toMatchObject({ fault: { way: "keep", why: { kind: "unreached" } }, draft: { words: "One" } });
    desk.mac.posted = [kept(note("a", { words: "One" }))];
    await desk.noting.keep();
    expect(desk.posts.map(({ body }) => body["once"])).toEqual(["n1", "n1"]);
  });
  it("is the same note with other words too, where it was kept the first time unheard", async () => {
    await write("One");
    await desk.noting.keep();
    desk.noting.write("Two");
    desk.mac.posted = [kept(note("a", { words: "Two" }))];
    await desk.noting.keep();
    expect(desk.posts).toHaveLength(2);
    expect(desk.posts.at(-1)).toMatchObject({ to: "notes", body: { once: "n1", words: "Two" } });
    expect(desk.noting.state().draft).toBeNull();
  });
  it("says what is private until none of it stands there", async () => {
    await write("The key is hunter2 and Ada");
    desk.mac.posted = [good({ note: null, refused: "There is private text in it.", marks: ["hunter2", "Ada"] })];
    await desk.noting.keep();
    expect(desk.noting.state().fault).toMatchObject({ marks: ["hunter2", "Ada"], why: { says: "There is private text in it." } });
    desk.noting.write("The key is gone and Ada");
    expect(desk.noting.state().fault).not.toBeNull();
    desk.noting.write("The key is gone");
    expect(desk.noting.state().fault).toBeNull();
  });
  it("is not sent with nothing in it", async () => {
    await write("  ");
    await desk.noting.keep();
    await desk.noting.tell("a1");
    expect(desk.posts).toEqual([]);
  });
  it("outlives a reload of the page, on its own page alone", async () => {
    await write("Half a");
    const again = desk.make();
    expect(again.state().draft).toMatchObject({ words: "Half a", once: "n1", quote: "A token opens one door." });
    expect(desk.make("other").state().draft).toBeNull();
    again.start();
    again.stop();
    expect(desk.make().state().draft).toBeNull();
  });
  it("stays where the sheet is put away, and goes with Go back", async () => {
    await write("Half a");
    desk.noting.shut();
    desk.noting.open(KEYS, "");
    expect(desk.noting.state().draft).toMatchObject({ words: "", need: "D_1", once: "n3" });
    desk.noting.shut();
    desk.noting.open(TOKENS, "");
    expect(desk.noting.state().draft).toMatchObject({ words: "Half a", quote: "A token opens one door.", once: "n1" });
    desk.noting.leave();
    desk.noting.open(TOKENS, "Other.");
    expect(desk.noting.state().draft).toMatchObject({ words: "", quote: "Other.", once: "n5" });
    desk.noting.shut();
    expect(desk.typed.read()).toBeNull();
    desk.noting.shut();
    desk.noting.leave();
    desk.noting.write("nowhere");
    expect(desk.noting.state().draft).toBeNull();
  });
  it("tells nobody who has put the sheet away, and has the words the next time", async () => {
    await write("Half a");
    let come: (answer: Answer<unknown>) => void = () => undefined;
    desk.mac.posted = [new Promise((done) => (come = done)), kept(note("a", { words: "Half a" }))];
    const going = desk.noting.keep();
    desk.noting.shut();
    come(UNREACHED);
    await going;
    expect(desk.noting.state()).toMatchObject({ draft: null, fault: null, doing: null });
    desk.noting.open(TOKENS, "");
    const more = desk.noting.keep();
    desk.noting.shut();
    await more;
    expect(desk.noting.state()).toMatchObject({ draft: null, left: null });
    expect(desk.typed.read()).toBeNull();
  });
  it("gives a note there is other words", async () => {
    await start({ notes: [note("a")] });
    desk.noting.change(note("a"));
    expect(desk.noting.state().draft).toMatchObject({ note: "a", words: "Words of a" });
    desk.noting.write("Better");
    desk.mac.posted = [kept(note("a", { words: "Better" }))];
    await desk.noting.keep();
    expect(desk.posts).toEqual([{ to: "notes/change", body: { id: "a", do: "change", words: "Better" } }]);
  });
});

describe("a note that goes to an agent", () => {
  const tell = async (state: Parameters<typeof sent>[0] = "held") => {
    await start({ agents: [AGENT] });
    desk.noting.open(TOKENS, "A sentence.");
    desk.noting.write("Mind this.");
    desk.mac.posted = [good(sent(state, { text: "typed" }))];
    desk.mac.notes = good(notes({ told: [told(sent(state))] }));
    await desk.noting.tell(AGENT.session);
    await settled();
  };
  it("is one message, and what it said stays here until it has arrived", async () => {
    await tell();
    expect(desk.posts).toEqual([
      { to: "notes/tell", body: { once: "n2", session: "a1", project: "billing", page: "bill", place: "tokens", heading: "Tokens", quote: "A sentence.", words: "Mind this." } },
    ]);
    expect(desk.noting.state()).toMatchObject({ draft: null, left: { told: "m1" } });
    expect(desk.notes.state().data?.told[0]?.sent.text).toBeNull();
    expect(desk.typed.read()).toContain("Mind this.");
    desk.mac.notes = good(notes({ told: [told(sent("delivered"))] }));
    await desk.notes.wake();
    expect(desk.typed.read()).toBeNull();
  });
  it("is the same message sent again, and another one with other words", async () => {
    await start({ agents: [AGENT] });
    desk.noting.open(TOKENS, "");
    desk.noting.write("One");
    await desk.noting.tell("a1");
    await desk.noting.tell("a1");
    desk.noting.write("Two");
    await desk.noting.tell("a1");
    expect(desk.posts.map(({ body }) => body["once"])).toEqual(["n2", "n2", "n3"]);
    expect(desk.noting.state().fault).toMatchObject({ way: "tell" });
  });
  it("gives its words back with Undo", async () => {
    await tell();
    desk.mac.posted = [good(sent("cancelled"))];
    desk.mac.notes = good(notes());
    await desk.noting.untell("m1");
    expect(desk.posts.at(-1)).toEqual({ to: "notes/untell", body: { id: "m1" } });
    desk.noting.open(TOKENS, "");
    expect(desk.noting.state().draft).toMatchObject({ words: "Mind this.", onceTold: "n4" });
  });
  it("stands where it is when it is too late for that", async () => {
    await tell();
    desk.mac.posted = [refused("It is on its way already and cannot be taken back.")];
    await desk.noting.untell("m1");
    expect(desk.notes.state().fault).toMatchObject({ id: "m1" });
    expect(desk.typed.read()).toContain("Mind this.");
  });
  it("is sent again with its words under a new name, and takes the place of the one that was not sent", async () => {
    await tell("refused");
    desk.noting.again(told(sent("refused")));
    expect(desk.noting.state().draft).toMatchObject({ words: "Mind this.", again: "m1", onceTold: "n4" });
    desk.mac.posted = [good(sent("held", { id: "m2" }))];
    desk.mac.notes = good(notes({ told: [told(sent("held", { id: "m2" })), told(sent("refused"))] }));
    await desk.noting.tell("a1");
    expect(desk.noting.state().replaced).toEqual(["m1"]);
    expect(desk.make().state().replaced).toEqual(["m1"]);
    desk.mac.notes = good(notes());
    await desk.notes.wake();
    expect(desk.noting.state().replaced).toEqual([]);
  });
  it("is sent again from an empty sheet where its words are gone", async () => {
    await start({ told: [told(sent("refused"))] });
    desk.noting.again(told(sent("refused")));
    expect(desk.noting.state().draft).toMatchObject({ words: "", again: "m1", heading: "Tokens" });
  });
});
