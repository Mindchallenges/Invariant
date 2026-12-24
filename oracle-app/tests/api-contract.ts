import { expect, it } from "vitest";
import type { Answer } from "../src/entities/answer";
import type { Bytes, Route } from "../src/entities/route";
import type { Api } from "../src/adapters/api";

export const getLine: Route<null, { name: string }> = { method: "GET", path: "/api/v1/lines/<project>" };
export const postNote: Route<{ words: string }, { kept: boolean }> = { method: "POST", path: "/api/v1/notes" };
export const getFile: Route<null, Bytes> = { method: "GET", path: "/api/v1/files/<name>" };
export const postFile: Route<Bytes, null> = { method: "POST", path: "/api/v1/files/<name>" };

/** What every client is asked for here, by method and address. */
export const ANSWERS: Readonly<Record<string, Answer<unknown>>> = {
  "GET /api/v1/lines/Billing?before=3": { ok: true, data: { name: "Billing" } },
  "GET /api/v1/lines/A%20site": {
    ok: false,
    problem: { kind: "refused", says: "It cannot be read.", status: 404 },
  },
  "POST /api/v1/notes": { ok: true, data: { kept: true } },
  "POST /api/v1/notes?again=1": {
    ok: false,
    problem: { kind: "refused", says: "It is busy.", status: 409 },
  },
  "POST /api/v1/files/a": { ok: true, data: null },
  "GET /api/v1/files/a": { ok: true, data: new Blob(["abc"]) },
  "GET /api/v1/files/b": { ok: false, problem: { kind: "refused", says: "It is gone.", status: 404 } },
};

/**
 * The one set of tests both clients are held to (ADR-045 D14, Liskov
 * substitution). `sent` says what reached the other side, as it arrived there.
 */
export function keepsToThePorts(make: () => Api & { sent: () => Promise<unknown[]> }): void {
  const project = (name: string) => ({ parts: { project: name } });

  it("gives the data of an answer", async () => {
    const asked = { ...project("Billing"), query: { before: "3" } };
    expect(await make().reader.read(getLine, asked)).toEqual({ ok: true, data: { name: "Billing" } });
  });
  it("gives a refusal in the engine's words, as a value", async () => {
    expect(await make().reader.read(getLine, project("A site"))).toEqual(ANSWERS["GET /api/v1/lines/A%20site"]);
    expect(await make().sender.send(postNote, { words: "a" }, { query: { again: "1" } })).toEqual(
      ANSWERS["POST /api/v1/notes?again=1"],
    );
  });
  it("says so where no answer comes, and does not throw", async () => {
    const unreached = { ok: false, problem: { kind: "unreached" } };
    expect(await make().reader.read(getLine, project("nobody"))).toEqual(unreached);
    expect(await make().sender.send(postNote, { words: "a" }, { query: { to: "nobody" } })).toEqual(unreached);
  });
  it("refuses a route whose part is missing", async () => {
    await expect(make().reader.read(getLine)).rejects.toThrow('needs its part "project"');
    await expect(make().sender.send(postFile, new Blob())).rejects.toThrow('needs its part "name"');
  });
  it("gives a file as its bytes, or why it is not to be had", async () => {
    const { files } = make();
    const named = (name: string) => files.read(getFile, { parts: { name } });
    const file = await named("a");
    expect(file.ok && file.data.size).toBe(3);
    expect(await named("b")).toEqual(ANSWERS["GET /api/v1/files/b"]);
    expect(await named("c")).toEqual({ ok: false, problem: { kind: "unreached" } });
  });
  it("sends a value as it is, and a file as its bytes", async () => {
    const { sender, sent } = make();
    expect(await sender.send(postNote, { words: "Zu groß" })).toEqual({ ok: true, data: { kept: true } });
    expect(await sender.send(postFile, new Blob(["abc"]), { parts: { name: "a" } })).toEqual({ ok: true, data: null });
    expect(await sent()).toEqual([{ words: "Zu groß" }, "abc"]);
  });
  it("measures a body as it travels, and sends none that is too long", async () => {
    const { sender, sent } = make();
    const tooLong = { ok: false, problem: { kind: "too-long" } };
    // {"words":""} is 12 bytes, and each of these letters is two.
    expect(await sender.send(postNote, { words: "ß".repeat(2043) })).toEqual(tooLong);
    expect(await sender.send(postFile, new Blob(["abcd"]), { parts: { name: "a" }, most: 3 })).toEqual(tooLong);
    expect(await sent()).toEqual([]);
    expect((await sender.send(postNote, { words: "ß".repeat(2042) })).ok).toBe(true);
    expect((await sender.send(postNote, { words: "ß".repeat(2043) }, { most: 5000 })).ok).toBe(true);
  });
}
