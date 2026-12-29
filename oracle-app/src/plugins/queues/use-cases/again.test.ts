import { describe, expect, it, onTestFinished, vi } from "vitest";
import { type Answer, happened } from "../../../sdk/use-cases";
import { aHeader, aHost, onDeed } from "../../../../tests/a-host";
import { settled } from "../../../../tests/hand-clock";
import { BILLING, at, end, good, line, lines, refused, run, stop, stops } from "../tests/a-line";
import type { Adding, AddingPlan } from "../entities/contract";
import recordedAdding from "../tests/adding.json";
import { createAdding } from "./adding";
import { createFront, newPlace } from "./lines";

/** The lines, opened again after their screen was closed. */

const GET = at("lines");
const more = (side: string, from: string) => at("stops", { project: BILLING, side, from: `${BILLING}|stop:${from}` });
const ids = (found: readonly { key: string }[] | undefined) => found?.map(({ key }) => key.split(":")[1]) ?? [];
const middle = (says = "Under way") =>
  line({ says, past: run(20, 27), now: [stop("Q28", "running")], next: run(29, 36, "ready"), earlier: end(19, "earlier", "Q20"), later: end(24, "more", "Q36") });

/** Read on to its beginning, looked at for a while, and left. */
async function left() {
  const recorded: Record<string, Answer<unknown>> = {
    [GET]: good(lines({ lines: [middle()] })),
    [more("past", "Q20")]: good(stops(run(10, 19), end(9, "earlier", "Q10"))),
    [more("past", "Q10")]: good(stops(run(1, 9))),
  };
  const [host, place] = [aHost(recorded), newPlace()];
  const age = await aHeader(host.clock);
  const first = createFront(host.reader, host.clock, place);
  first.start();
  await settled();
  first.more(BILLING, "past");
  await settled();
  // What lies further back was read later.
  await host.clock.pass(10_000);
  first.more(BILLING, "past");
  await settled();
  first.toggle("fold");
  await host.clock.pass(60_000);
  const shown = () => ids(first.state().lines.get(BILLING)?.shown.past);
  expect(shown()).toHaveLength(27);
  first.stop();
  await host.clock.pass(1000);
  const again = () => {
    const front = createFront(host.reader, host.clock, place);
    return { front, past: () => ids(front.state().lines.get(BILLING)?.shown.past), of: () => front.state().lines.get(BILLING) };
  };
  return { host, recorded, first, again, age };
}

describe("the lines that are opened again", () => {
  it("are drawn at once, as far as they were loaded, with the folds that were open", async () => {
    const { again, first } = await left();
    const { front, past } = again();
    expect(past()[0]).toBe("Q1");
    expect(past()).toHaveLength(27);
    expect([...front.state().open]).toEqual(["fold"]);
    // Nobody is told of stops that came in long ago.
    expect(front.state().lines.get(BILLING)?.added).toBeNull();
    // And what the closed screen had is not there a second time.
    expect([first.state().data, first.state().lines.size]).toEqual([null, 0]);
  });
  it("are as old as the oldest of what was loaded, until that is read again, though the line says the same", async () => {
    const { host, recorded, again, age } = await left();
    expect(age()).toBeLessThan(6);
    let come: (answer: Answer<unknown>) => void = () => undefined;
    recorded[more("past", "Q20")] = new Promise((then) => (come = then)) as never;
    const { front, past } = again();
    // A screen that is not open counts for nothing.
    expect(age()).toBeLessThan(6);
    front.start();
    expect(age()).toBe(71);
    await settled();
    // The line itself is new by now, and the stops around it are not.
    expect(front.state().readAt).toBe(host.clock.now());
    expect(age()).toBe(71);
    recorded[more("past", "Q12")] = good(stops(run(1, 11)));
    come(good(stops(run(12, 19), end(11, "earlier", "Q12"))));
    await settled();
    expect(age()).toBeLessThan(6);
    expect(past()).toHaveLength(27);
    front.stop();
    expect(age()).toBeLessThan(6);
  });
  it("are tried again where that could not be read, and count until it was", async () => {
    const { host, recorded, again, age } = await left();
    const kept = recorded[more("past", "Q20")];
    delete recorded[more("past", "Q20")];
    const { front, past } = again();
    front.start();
    await settled();
    expect([age(), past().length]).toEqual([71, 27]);
    recorded[more("past", "Q20")] = kept as Answer<unknown>;
    await host.clock.pass(5000);
    expect(age()).toBeLessThan(6);
    front.stop();
  });
  it("are read again as a whole where the line is another by now", async () => {
    const { recorded, again, age } = await left();
    recorded[GET] = good(lines({ lines: [middle("Paused")] }));
    recorded[more("past", "Q20")] = good(stops(run(5, 19)));
    const { front, past, of } = again();
    front.start();
    await settled();
    expect(of()?.line.says).toBe("Paused");
    expect(past()[0]).toBe("Q5");
    expect(age()).toBeLessThan(6);
    front.stop();
  });
  it("are drawn with nothing from before what was done, also not what was loaded around them", async () => {
    const { recorded, again, age } = await left();
    happened();
    const { front, past } = again();
    expect([front.state().data, past()]).toEqual([null, []]);
    front.start();
    await settled();
    expect(past()).toEqual(ids(run(20, 27)));
    expect(age()).toBeLessThan(6);
    front.stop();
    expect(recorded[GET]).toBeDefined();
  });
  it("are drawn with nothing the Mac refuses to say again", async () => {
    const { recorded, again, age } = await left();
    recorded[GET] = refused("No.", 403);
    const { front } = again();
    front.start();
    expect(age()).toBe(71);
    await settled();
    expect(front.state()).toMatchObject({ data: null, problem: { kind: "refused" } });
    // Neither its stops are left, which name a task on its sheet, nor their age.
    expect([front.state().lines.size, age() < 6]).toEqual([0, true]);
    front.stop();
  });
  it("count for nothing once their screen is closed, read again or not", async () => {
    const { recorded, again, age } = await left();
    recorded[more("past", "Q20")] = new Promise(() => undefined) as never;
    const { front } = again();
    front.start();
    await settled();
    expect(age()).toBe(71);
    front.stop();
    expect(age()).toBeLessThan(6);
  });
  it("forget the age of a line that is there no more", async () => {
    const { recorded, again, age } = await left();
    recorded[GET] = good(lines({ lines: [] }));
    const { front } = again();
    front.start();
    await settled();
    expect(age()).toBeLessThan(6);
    front.stop();
  });
  it("have each task once, also where one that was loaded further on has begun since", async () => {
    const now = (...more: string[]) => line({ past: run(20, 27), now: ["Q28", ...more].map((id) => stop(id, "running")), next: run(29, 36, "ready"), earlier: null, later: end(24, "more", "Q36") });
    const recorded: Record<string, Answer<unknown>> = {
      [GET]: good(lines({ lines: [now()] })),
      [more("next", "Q36")]: good(stops(run(37, 46, "ready"), end(14, "more", "Q46"))),
    };
    const [host, place] = [aHost(recorded), newPlace()];
    const first = createFront(host.reader, host.clock, place);
    first.start();
    await settled();
    first.more(BILLING, "next");
    await settled();
    // The next look is on its way as the screen is left, and comes in after it.
    let come: (answer: Answer<unknown>) => void = () => undefined;
    recorded[GET] = new Promise((then) => (come = then)) as never;
    await host.clock.pass(5000);
    first.stop();
    come(good(lines({ lines: [now("Q45")] })));
    await settled();
    const shown = createFront(host.reader, host.clock, place).state().lines.get(BILLING)?.shown;
    expect([ids(shown?.now), ids(shown?.next)]).toEqual([["Q28", "Q45"], ids(run(29, 46)).filter((id) => id !== "Q45")]);
  });
  it("end where two pages that were loaded lead back to each other, from the memory and from the Mac", async () => {
    const now = (says: string) => line({ says, past: [], now: [stop("Q28", "running")], next: run(29, 36, "ready"), later: end(24, "more", "Q36") });
    const recorded: Record<string, Answer<unknown>> = {
      [GET]: good(lines({ lines: [now("a")] })),
      [more("next", "Q36")]: good(stops(run(37, 46, "ready"), end(14, "more", "Q46"))),
      [more("next", "Q46")]: good(stops(run(47, 56, "ready"), end(4, "more", "Q56"))),
    };
    const [host, place] = [aHost(recorded), newPlace()];
    let looks = 0;
    const again: typeof host.reader.again = (route, asked) => {
      looks += 1;
      if (looks > 100) throw new Error("It goes on without an end.");
      return host.reader.again(route, asked);
    };
    const make = () => createFront({ ...host.reader, again }, host.clock, place);
    const first = make();
    first.start();
    await settled();
    first.more(BILLING, "next");
    await settled();
    first.more(BILLING, "next");
    await settled();
    // Q36 is moved behind Q55 between the two, so the second leads back to the first.
    recorded[GET] = good(lines({ lines: [now("b")] }));
    recorded[more("next", "Q46")] = good(stops([...run(47, 55, "ready"), stop("Q36", "ready")], end(5, "more", "Q36")));
    const thrown = vi.fn();
    process.on("unhandledRejection", thrown);
    onTestFinished(() => void process.off("unhandledRejection", thrown));
    looks = 0;
    await host.clock.pass(5000);
    const drawn = () => ids(make().state().lines.get(BILLING)?.shown.next);
    expect(looks).toBeLessThan(5);
    expect(ids(first.state().lines.get(BILLING)?.shown.next)).toEqual(ids(run(29, 55)));
    // As it was loaded by somebody who had one stop more.
    first.stop();
    place.loaded = new Map([[BILLING, { past: 0, next: 20 }]]);
    looks = 0;
    expect(drawn()).toEqual(ids(run(29, 55)));
    expect(looks).toBeLessThan(6);
  });
  it("let go of what was loaded around a line where the Mac refuses to say it again", async () => {
    const { recorded, again, age } = await left();
    recorded[more("past", "Q20")] = refused("It is another line.", 409);
    const { front, past } = again();
    front.start();
    await settled();
    expect(past()).toEqual(ids(run(20, 27)));
    expect(age()).toBeLessThan(6);
    front.stop();
  });
  it("keep what the Mac said to this very screen where it refuses to say it again", async () => {
    const { host, recorded, again } = await left();
    const { front, past } = again();
    front.start();
    await settled();
    expect(past()).toHaveLength(27);
    recorded[GET] = good(lines({ lines: [middle("Paused")] }));
    recorded[more("past", "Q20")] = refused("Not now.", 503);
    await host.clock.pass(5000);
    expect(past()).toHaveLength(27);
    front.stop();
  });
  it("and where somebody else is told that this device is not trusted, but for what the Mac said to this screen", async () => {
    const { host, recorded, again, age } = await left();
    recorded[more("past", "Q20")] = new Promise(() => undefined) as never;
    const { front, past } = again();
    front.start();
    await settled();
    expect(past()).toHaveLength(27);
    recorded["GET /api/v1/other"] = { ok: false, problem: { kind: "unpaired" } };
    await host.reader.read({ method: "GET", path: "/api/v1/other" });
    expect(past()).toEqual(ids(run(20, 27)));
    expect(age()).toBeLessThan(6);
    front.stop();
  });
  it("draw the same screen again where it is only begun again", async () => {
    const { again } = await left();
    const { front, past } = again();
    front.start();
    front.stop();
    expect(front.state().data).toBeNull();
    front.start();
    expect(past()).toHaveLength(27);
    front.stop();
  });
});

describe("the sheet that adds a task, opened again", () => {
  const CAN = recordedAdding.adding as unknown as Readonly<Record<keyof typeof recordedAdding.adding, Adding>>;
  const FREE = recordedAdding.plans.free as unknown as AddingPlan;
  const [HERE, THERE] = CAN.usual.projects.map(({ key }) => key) as [string, string];
  const [ADDING, OTHER] = [HERE, THERE].map((project) => at("adding", { project })) as [string, string];
  const failed = (kind: "unpaired" | "unreached") => ({ ok: false, problem: { kind } }) as Answer<never>;

  async function closed() {
    const recorded: Record<string, Answer<unknown>> = { [ADDING]: good(CAN.usual), [OTHER]: good(CAN.another), "POST /api/v1/adding/plan": good(FREE) };
    const host = aHost(recorded);
    const make = () => createAdding({ ...host, project: HERE, onChanged: () => undefined });
    const first = make();
    first.start();
    await settled();
    first.stop();
    return { host, recorded, make };
  }

  it("knows at once what a task can be, and nothing of it any more where this device is not trusted", async () => {
    const { recorded, make } = await closed();
    recorded[ADDING] = failed("unpaired");
    const again = make();
    expect(again.state()).toMatchObject({ data: CAN.usual, isRead: true });
    again.start();
    await settled();
    expect(again.state()).toMatchObject({ data: null, isRead: false, problem: { kind: "unpaired" } });
    again.stop();
  });
  it("keeps the names of the projects while another one's is not read, and says that it is not", async () => {
    const { recorded, make } = await closed();
    recorded[OTHER] = failed("unreached");
    const again = make();
    again.start();
    await settled();
    again.move(THERE);
    await settled();
    expect(again.state()).toMatchObject({ data: CAN.usual, isRead: false, problem: { kind: "unreached" } });
    again.stop();
  });
  it("says how old the names of another project are until the one that is picked is read", async () => {
    const { host, recorded, make } = await closed();
    const age = await aHeader(host.clock);
    await host.clock.pass(500_000);
    let come: (answer: Answer<unknown>) => void = () => undefined;
    recorded[ADDING] = new Promise(() => undefined) as never;
    recorded[OTHER] = new Promise((then) => (come = then)) as never;
    const again = make();
    again.start();
    again.move(THERE);
    expect([again.state().data === CAN.usual, again.state().isRead, age()]).toEqual([true, false, 500]);
    // Nor where a third one is picked before that is read.
    const third = "/work/third";
    recorded[at("adding", { project: third })] = new Promise(() => undefined) as never;
    again.move(third);
    expect(age()).toBe(500);
    again.move(THERE);
    // Put away and begun again it is no younger, and meanwhile it counts for nothing.
    again.stop();
    expect(age()).toBeLessThan(6);
    again.start();
    expect(age()).toBe(500);
    come(good(CAN.another));
    await settled();
    expect([again.state().data, age() < 6]).toEqual([CAN.another, true]);
    again.stop();
  });
  it("lets those names go where somebody is told that this device is not trusted", async () => {
    const { host, recorded, make } = await closed();
    recorded[OTHER] = new Promise(() => undefined) as never;
    const again = make();
    again.start();
    again.move(THERE);
    recorded["GET /api/v1/other"] = failed("unpaired");
    await host.reader.read({ method: "GET", path: "/api/v1/other" });
    expect(again.state().data).toBeNull();
    again.stop();
  });
  it("asks for a plan, which changes nothing, so no other screen is emptied by it", async () => {
    const { host, make } = await closed();
    const told = vi.fn();
    const again = make();
    again.start();
    onTestFinished(onDeed(told));
    again.write("Send the invoice again.");
    await host.clock.pass(600);
    expect(host.sent).toHaveLength(1);
    expect(told.mock.calls.map(([changes]) => changes as unknown)).toEqual([[], []]);
    again.stop();
  });
});
