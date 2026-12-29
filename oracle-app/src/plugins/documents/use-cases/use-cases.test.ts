import { describe, expect, it, vi } from "vitest";
import { createHandKept } from "../../../../tests/a-host";
import { createHandClock, settled } from "../../../../tests/hand-clock";
import { block, page, paragraph, part } from "../tests/a-library";
import { type Answer, type Reader, type Sender, answered, failed } from "../../../sdk/use-cases";
import type { PageRead } from "../entities/contract";
import type { Where } from "../entities/where";
import { createAsking } from "./asking";
import { getDocuments } from "../entities/contract";
import { createLooking } from "./looking";
import { createReading } from "./reading";
import { createSpots } from "./spots";

describe("where somebody stopped reading", () => {
  const spot = { edition: "e", part: 1, block: 2, offset: 3, place: "why" };
  const text = (name: string) => ({ project: "billing", page: name, draft: null });
  it("is kept for each text, the last sixty of them", () => {
    const spots = createSpots(createHandKept());
    for (let at = 0; at < 61; at += 1) spots.keep(text(`${at}`), spot);
    expect(spots.of(text("0"))).toBeNull();
    expect(spots.of(text("60"))).toEqual(spot);
    spots.keep(text("60"), null);
    expect(spots.of(text("60"))).toBeNull();
  });
  it("is nothing where the browser kept something else", () => {
    expect(createSpots(createHandKept("{")).of(text("a"))).toBeNull();
    expect(createSpots(createHandKept("{}")).of(text("a"))).toBeNull();
  });
});

describe("asking", () => {
  it("shows the answer to the last question, whatever comes late", async () => {
    const clock = createHandClock();
    const answers: Record<string, (answer: Answer<string>) => void> = {};
    const asking = createAsking((word: string) => new Promise<Answer<string>>((done) => (answers[word] = done)), clock);
    asking.ask("a");
    asking.ask("ab", 250);
    await clock.pass(250);
    answers["ab"]?.(answered("two"));
    answers["a"]?.(answered("one"));
    await settled();
    expect(asking.state()).toEqual({ asked: "ab", data: "two", answers: "ab", problem: null });
    asking.ask(null);
    expect(asking.state().data).toBeNull();
  });
  it("asks again where no answer came, and takes a refusal as it is", async () => {
    const clock = createHandClock();
    const refused = failed({ kind: "refused", says: "There is nothing to draw here.", status: 404 });
    const read = vi.fn<() => Promise<Answer<string>>>(async () => refused).mockResolvedValueOnce(failed({ kind: "unreached" }));
    const asking = createAsking(read, clock);
    asking.ask("a");
    await settled();
    await clock.pass(2000);
    expect(read).toHaveBeenCalledTimes(2);
    expect(asking.state().problem).toMatchObject({ says: "There is nothing to draw here." });
    await clock.pass(600_000);
    expect(read).toHaveBeenCalledTimes(2);
  });
});

describe("a look at a page", () => {
  const looked = { project: "billing", page: "bill", edition: "e1" };
  function make() {
    const clock = createHandClock();
    const send = vi.fn(async () => answered(null));
    const front = { on: true };
    const looking = createLooking({ send } as unknown as Sender, clock, { is: () => front.on });
    return { clock, send, front, looking };
  }
  it("is told once a page was in front for five seconds, and once only", async () => {
    const { clock, send, front, looking } = make();
    looking.at(looked);
    await clock.pass(3000);
    front.on = false;
    await clock.pass(9000);
    expect(send).not.toHaveBeenCalled();
    front.on = true;
    await clock.pass(2000);
    expect(send).toHaveBeenCalledExactlyOnceWith(expect.objectContaining({ method: "POST" }), looked, { changes: [getDocuments] });
    looking.at(looked);
    await clock.pass(9000);
    expect(send).toHaveBeenCalledTimes(1);
  });
  it("is none where the page was left before, or is a draft", async () => {
    const { clock, send, looking } = make();
    looking.at(looked);
    await clock.pass(4000);
    looking.leave();
    looking.at(null);
    await clock.pass(9000);
    expect(send).not.toHaveBeenCalled();
  });
});

describe("reading a text", () => {
  const where: Where = { project: "billing", page: "bill", need: null, place: null, draft: null };
  const parts = Array.from({ length: 20 }, (_, number) =>
    part(number, [block(paragraph(`part ${number}`, { places: `p${number}` })), block(paragraph("more"))]),
  );
  const long = (number: number, more: Partial<PageRead> = {}) => page({ parts: 20, shown: parts[number] ?? part(0, []), ...more });
  type Asked = Record<string, string>;

  function make(asked: Partial<Where> = {}, first: string | null = null) {
    const clock = createHandClock();
    const front = { on: true };
    const spots = createSpots(createHandKept(first));
    const now = { edition: "e1", down: false, page: (query: Asked): Answer<PageRead> => answered(long(Number(query["place"]?.slice(1) ?? 0), { edition: now.edition })) };
    const questions: Asked[] = [];
    const reader: Reader = {
      async read(route, { query = {} } = {}) {
        questions.push(query);
        if (route.path.endsWith("/page")) return now.page(query) as never;
        if (now.down) return failed({ kind: "unreached" });
        if (query["edition"] !== now.edition) return failed({ kind: "refused", says: "These documents are newer now.", status: 409 });
        return answered(parts[Number(query["part"])]) as never;
      },
    };
    const reading = createReading({ reader, clock, front: { is: () => front.on }, spots }, { ...where, ...asked });
    const numbers = () => reading.state().parts.map(({ number }) => number);
    return { clock, front, spots, now, questions, reading, numbers };
  }

  it("opens at the top with one part, and reads on at both ends", async () => {
    const { reading, numbers } = make();
    reading.start();
    await settled();
    expect(numbers()).toEqual([0]);
    expect(reading.state().aim).toMatchObject({ place: null, spot: null });
    reading.more("before");
    reading.more("after");
    reading.more("after");
    await settled();
    expect(numbers()).toEqual([0, 1]);
  });
  it("opens in the middle at a place, and reads what is before it when asked", async () => {
    const { reading, numbers } = make({ place: "p7" });
    reading.start();
    await settled();
    expect(numbers()).toEqual([7]);
    reading.more("before");
    await settled();
    expect(numbers()).toEqual([6, 7]);
  });
  it("lets the farthest parts go once the reader rests", async () => {
    const { reading, numbers } = make();
    reading.start();
    await settled();
    for (let at = 0; at < 14; at += 1) {
      reading.more("after");
      await settled();
    }
    expect(numbers()).toHaveLength(15);
    expect(reading.at({ part: 13, block: 1, offset: 5 })).toBe("p13");
    expect(numbers()).toEqual([3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]);
  });
  it("comes back exactly to where it was left, by the address or by a tap", async () => {
    const first = make({ place: "p4" });
    first.reading.start();
    await settled();
    first.reading.at({ part: 5, block: 1, offset: 12 });
    const spot = { edition: "e1", part: 5, block: 1, offset: 12, place: "p5" };
    expect(first.spots.of({ ...where, page: "bill" })).toEqual({ ...spot, place: "p4" });

    const left = JSON.stringify([[JSON.stringify(["billing", "bill", null]), { ...spot, place: "p4" }]]);
    const again = make({ place: "p4" }, left);
    again.reading.start();
    await settled();
    expect(again.numbers()).toEqual([5]);
    expect(again.reading.state().aim?.spot).toMatchObject({ part: 5, offset: 12 });

    const top = make({}, left);
    top.reading.start();
    await settled();
    expect(top.numbers()).toEqual([0]);
    expect(top.reading.state().left).toMatchObject({ part: 5 });
    top.reading.resume();
    await settled();
    expect(top.numbers()).toEqual([5]);
    expect(top.reading.state().left).toBeNull();
  });
  it("moves inside what is there without asking, and asks for what is not", async () => {
    const { reading, questions, numbers } = make();
    reading.start();
    await settled();
    reading.to("p0");
    expect(reading.state().aim).toMatchObject({ place: "p0", number: 2 });
    expect(questions).toHaveLength(1);
    reading.to("p9");
    await settled();
    expect(numbers()).toEqual([9]);
    reading.to(null);
    await settled();
    expect(numbers()).toEqual([0]);
  });
  it("offers a newer edition and moves nothing until it is taken", async () => {
    const { reading, clock, now, numbers } = make({ place: "p7" });
    reading.start();
    await settled();
    reading.at({ part: 7, block: 1, offset: 0 });
    now.edition = "e2";
    await clock.pass(60_000);
    expect(reading.state()).toMatchObject({ newer: true, page: { edition: "e1" } });
    reading.renew();
    await settled();
    expect(reading.state()).toMatchObject({ newer: false, page: { edition: "e2" }, aim: { place: "p7" } });
    expect(numbers()).toEqual([7]);
  });
  it("takes the newer one by itself where the old one cannot be read on", async () => {
    const { reading, now, numbers } = make();
    reading.start();
    await settled();
    now.edition = "e2";
    reading.more("after");
    await settled();
    expect(reading.state().page?.edition).toBe("e2");
    expect(numbers()).toEqual([0]);
  });
  it("says which end could not be read on, and tries again when asked", async () => {
    const { reading, now, numbers } = make();
    reading.start();
    await settled();
    now.down = true;
    reading.more("after");
    await settled();
    expect(reading.state()).toMatchObject({ stuck: "after", loading: null });
    now.down = false;
    reading.more("after");
    await settled();
    expect(reading.state().stuck).toBeNull();
    expect(numbers()).toEqual([0, 1]);
  });
  it("waits for a draft that is being made and shows it as soon as it is there", async () => {
    const { reading, clock, now } = make({ draft: "s" });
    const draft = { session: "s", task: "Bill by date", says: "This is the page that has landed.", why: "The draft is being made readable.", showing: false };
    now.page = () => answered(long(0, { draft }));
    reading.start();
    await settled();
    expect(reading.state().page?.draft?.showing).toBe(false);
    now.page = () => answered(long(0, { edition: "d1", draft: { ...draft, why: null, showing: true } }));
    await clock.pass(5000);
    expect(reading.state().page).toMatchObject({ edition: "d1", draft: { showing: true } });
  });
  it("keeps trying where there is no page yet, and looks only while it is in front", async () => {
    const { reading, clock, now, front, questions } = make();
    now.page = () => failed({ kind: "refused", says: "The newest documents are being made readable now.", status: 503 });
    reading.start();
    await settled();
    expect(reading.state().problem).toMatchObject({ status: 503 });
    now.page = () => answered(long(0));
    await clock.pass(5000);
    expect(reading.state()).toMatchObject({ problem: null, page: { title: "One bill a month" } });
    front.on = false;
    const { length } = questions;
    await clock.pass(180_000);
    expect(questions).toHaveLength(length);
    reading.stop();
    front.on = true;
    await clock.pass(180_000);
    expect(questions).toHaveLength(length);
  });
});
