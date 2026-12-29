import { describe, expect, it, vi } from "vitest";
import type { Answer, Reader } from "../../../sdk/use-cases";
import { aHost, remembering } from "../../../../tests/a-host";
import { settled } from "../../../../tests/hand-clock";
import { BILLING, WEBSITE, at, end, good, line, lines, project, refused, run, stop, stops } from "../tests/a-line";
import { createFront, createOne } from "./lines";

const GET = at("lines");
const more = (side: string, from: string) => at("stops", { project: BILLING, side, from: `${BILLING}|stop:${from}` });
const ids = (found: readonly { key: string }[] | undefined) => found?.map(({ key }) => key.split(":")[1]) ?? [];

const middle = (more: Parameters<typeof line>[0] = {}) =>
  line({ past: run(20, 27), now: [stop("Q28", "running")], next: run(29, 36, "ready"), earlier: end(19, "earlier", "Q20"), later: end(24, "more", "Q36"), ...more });

async function started(recorded: Record<string, Answer<unknown>>) {
  const host = aHost(recorded);
  const front = createFront(host.reader, host.clock);
  front.start();
  await settled();
  return { host, front, of: (key = BILLING) => front.state().lines.get(key), recorded };
}

describe("the lines", () => {
  it("are read again every five seconds, and one that says the same is the same", async () => {
    const { host, front, of, recorded } = await started({ [GET]: good(lines({ lines: [middle(), line({ project: WEBSITE })] })) });
    const [billing, website] = [of(), of(WEBSITE)];
    expect(front.state().data?.nothing).toBe("No calls for you.");
    recorded[GET] = good(lines({ lines: [middle({ says: "Paused" }), line({ project: WEBSITE })] }));
    await host.clock.pass(5000);
    expect(of(WEBSITE)).toBe(website);
    expect(of()).not.toBe(billing);
    expect(of()?.line.says).toBe("Paused");
  });
  it("stay when the Mac does not answer, and one that is gone goes", async () => {
    const { host, front, of, recorded } = await started({ [GET]: good(lines()) });
    delete recorded[GET];
    await host.clock.pass(5000);
    expect(front.state().problem).toEqual({ kind: "unreached" });
    expect(of()).toBeDefined();
    recorded[GET] = good(lines({ lines: [] }));
    await host.clock.pass(60_000);
    expect(of()).toBeUndefined();
  });
  it("remember which folds are open", async () => {
    const { front } = await started({ [GET]: good(lines()) });
    front.toggle("a");
    front.toggle("b");
    front.toggle("a");
    expect([...front.state().open]).toEqual(["b"]);
  });
  it("tell whoever watches, and nobody after that", async () => {
    const { host, front } = await started({ [GET]: good(lines()) });
    const changed = vi.fn();
    const leave = front.watch(changed);
    await host.clock.pass(5000);
    expect(changed).toHaveBeenCalled();
    leave();
    changed.mockClear();
    front.toggle("a");
    front.stop();
    await host.clock.pass(50_000);
    expect(changed).not.toHaveBeenCalled();
  });
});

describe("more of a line", () => {
  it("is asked from the last stop that is drawn, and stands before the others", async () => {
    const { front, of } = await started({ [GET]: good(lines({ lines: [middle()] })), [more("past", "Q20")]: good(stops(run(1, 19))) });
    front.more(BILLING, "past");
    expect(of()?.loading).toBe("past");
    await settled();
    expect(ids(of()?.shown.past)).toHaveLength(27);
    expect(of()).toMatchObject({ loading: null, stuck: null, added: { side: "past", tasks: 19, number: 1 } });
    // There is nothing left on that side, and of a project nobody has there is no more either.
    front.more(BILLING, "past");
    front.more(WEBSITE, "past");
    expect(of()?.loading).toBeNull();
  });
  it("is said to have come in as far as it was put there: one that stands on the line already is not counted", async () => {
    const now = [stop("Q28", "running"), stop("Q40", "running")];
    const { front, of } = await started({ [GET]: good(lines({ lines: [middle({ now })] })), [more("next", "Q36")]: good(stops(run(37, 46, "ready"), end(14, "more", "Q46"))) });
    front.more(BILLING, "next");
    await settled();
    expect(of()?.shown.next).toHaveLength(8 + 9);
    expect(of()?.added).toEqual({ side: "next", tasks: 9, number: 1 });
  });
  it("is asked once, however often the reader is near the end", async () => {
    const { host, front } = await started({ [GET]: good(lines({ lines: [middle()] })) });
    const read = vi.spyOn(host.reader, "again");
    front.more(BILLING, "past");
    front.more(BILLING, "past");
    expect(read).toHaveBeenCalledTimes(1);
    await settled();
  });
  it("says so where the Mac did not answer, and can be asked again", async () => {
    const { front, of, recorded } = await started({ [GET]: good(lines({ lines: [middle()] })) });
    front.more(BILLING, "next");
    await settled();
    expect(of()).toMatchObject({ loading: null, stuck: "next" });
    recorded[more("next", "Q36")] = good(stops(run(37, 56, "ready"), end(4, "more", "Q56")));
    front.more(BILLING, "next");
    expect(of()?.stuck).toBeNull();
    await settled();
    expect(of()?.shown.next).toHaveLength(28);
    expect(of()?.shown.later?.count).toBe(4);
  });
  it("is let go where the line has changed since", async () => {
    const { front, of, recorded } = await started({ [GET]: good(lines({ lines: [middle()] })), [more("past", "Q20")]: good(stops(run(1, 19))) });
    front.more(BILLING, "past");
    await settled();
    recorded[more("next", "Q36")] = refused("The line has changed since you looked. Look again.", 409);
    front.more(BILLING, "next");
    await settled();
    expect(ids(of()?.shown.past)).toEqual(ids(run(20, 27)));
    expect(of()).toMatchObject({ loading: null, stuck: null, added: null });
  });
  it("is read again when its line has changed, as far as it was loaded", async () => {
    const { host, front, of, recorded } = await started({
      [GET]: good(lines({ lines: [middle()] })),
      [more("next", "Q36")]: good(stops(run(37, 56, "ready"), end(4, "more", "Q56"))),
      [more("past", "Q20")]: good(stops(run(1, 19))),
    });
    front.more(BILLING, "next");
    front.more(BILLING, "past");
    await settled();
    front.more(BILLING, "past");
    await settled();
    expect(ids(of()?.shown.past)[0]).toBe("Q1");
    // One far down the line was taken off.
    recorded[GET] = good(lines({ lines: [middle({ totals: "one less" })] }));
    recorded[more("next", "Q36")] = good(stops(run(38, 40, "ready"), end(17, "more", "Q40")));
    recorded[more("next", "Q40")] = good(stops(run(41, 57, "ready"), end(3, "more", "Q57")));
    await host.clock.pass(5000);
    expect(ids(of()?.shown.next)).not.toContain("Q37");
    expect(ids(of()?.shown.next).at(-1)).toBe("Q57");
    expect(of()?.shown.later?.count).toBe(3);
    expect(ids(of()?.shown.past)).toHaveLength(27);
    expect(of()?.added?.number).toBe(2);
  });
  it("keeps what it had where that cannot be read again", async () => {
    const { host, front, of, recorded } = await started({ [GET]: good(lines({ lines: [middle()] })), [more("past", "Q20")]: good(stops(run(1, 19))) });
    front.more(BILLING, "past");
    await settled();
    delete recorded[more("past", "Q20")];
    recorded[GET] = good(lines({ lines: [middle({ totals: "one less" })] }));
    await host.clock.pass(5000);
    expect(of()?.shown.past).toHaveLength(27);
  });
  it("comes to nothing where the line was changed under it", async () => {
    let answer: (found: Answer<unknown>) => void = () => undefined;
    const slow: Reader = { read: (route) => (route.path.endsWith("stops") ? new Promise((give) => (answer = give as typeof answer)) : Promise.resolve(good(lines({ lines: [now] })))) as never };
    let now = middle();
    const host = aHost();
    const front = createFront(remembering(slow, host.clock), host.clock);
    front.start();
    await settled();
    front.more(BILLING, "past");
    now = line({ past: run(90, 97), earlier: end(89, "earlier", "Q90") });
    await host.clock.pass(5000);
    answer(good(stops(run(1, 19))));
    await settled();
    expect(ids(front.state().lines.get(BILLING)?.shown.past)).toEqual(ids(run(90, 97)));
    expect(front.state().lines.get(BILLING)?.loading).toBeNull();
  });
});

describe("one project", () => {
  it("is read by its key, and its line grows as on the first screen", async () => {
    const host = aHost({ [at("line", { project: BILLING })]: good(project({ line: middle() })), [more("past", "Q20")]: good(stops(run(1, 19))) });
    const one = createOne(host.reader, host.clock, BILLING);
    one.start();
    await settled();
    expect(one.state().data?.asked).toBe("No calls for you here.");
    one.more(BILLING, "past");
    await settled();
    expect(one.state().lines.get(BILLING)?.shown.past).toHaveLength(27);
    await one.wake();
    expect(one.state().failures).toBe(0);
  });
});
