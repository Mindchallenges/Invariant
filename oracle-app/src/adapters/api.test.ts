import { describe, expect, it, vi } from "vitest";
import { ANSWERS, getFile, getLine, keepsToThePorts, postFile, postNote } from "../../tests/api-contract";
import { type Seen, createApi } from "./api";
import { createRecordedApi } from "./recorded-api";

const origin = { api: 1, build: "b", boot: "first" };
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });

const make = (fetch: typeof globalThis.fetch) => {
  const seen: Seen[] = [];
  const onMoved = vi.fn();
  return { seen, onMoved, ...createApi({ fetch, onSeen: (one) => seen.push(one), onMoved }) };
};

/** A server that has the shared answers, in their envelopes, and keeps what it was sent. */
const aServer = () => {
  const bodies: unknown[] = [];
  const fetch: typeof globalThis.fetch = async (address, options) => {
    const answer = ANSWERS[`${options?.method} ${String(address)}`];
    if (answer === undefined) throw new TypeError("Load failed");
    if (options?.method === "POST") bodies.push(options.body);
    // jsdom's Blob is no body of a Response.
    if (answer.ok && answer.data instanceof Blob) return new Response("abc");
    if (answer.ok) return json({ ...origin, data: answer.data });
    const { problem } = answer;
    return problem.kind === "refused" ? json({ ...origin, error: problem.says }, problem.status) : json({}, 500);
  };
  return { fetch, bodies };
};

describe("the client of the Mac", () => {
  keepsToThePorts(() => {
    const { fetch, bodies } = aServer();
    const sent = () =>
      Promise.all(bodies.map((body) => (body instanceof Blob ? textOf(body) : JSON.parse(String(body)))));
    return { ...make(fetch), sent };
  });

  const parts = { parts: { project: "Billing" } };
  const answerTo = async (response: Response) => {
    const made = make(async () => response);
    return { ...made, answer: await made.reader.read(getLine, parts) };
  };

  it("asks for nothing kept, as this device, for no longer than it is patient", async () => {
    const fetch = vi.fn<typeof globalThis.fetch>(async () => json({ ...origin, data: {} }));
    await make(fetch).reader.read(getLine, parts);
    const [address, options] = fetch.mock.calls[0] ?? [];
    expect(address).toBe("/api/v1/lines/Billing");
    expect(options).toMatchObject({ cache: "no-store", credentials: "same-origin", redirect: "manual" });
    expect(options?.signal).toBeInstanceOf(AbortSignal);
  });
  it("says what a body is: a value is JSON, a file is what it is", async () => {
    const fetch = vi.fn<typeof globalThis.fetch>(async () => json({ ...origin, data: null }));
    const { sender } = make(fetch);
    await sender.send(postNote, { words: "a" });
    await sender.send(postFile, new Blob(["a"], { type: "image/jpeg" }), { parts: { name: "a" } });
    const [value, file] = fetch.mock.calls.map(([, options]) => options);
    expect(value).toMatchObject({ method: "POST", headers: { "Content-Type": "application/json" } });
    // The browser names a Blob's own type.
    expect(file?.headers).toBeUndefined();
    expect(file).toMatchObject({ method: "POST", redirect: "manual", credentials: "same-origin" });
  });
  it("lets the browser keep a file, which is named by what is in it, and no answer", async () => {
    const fetch = vi.fn<typeof globalThis.fetch>(async () => new Response("abc"));
    await make(fetch).files.read(getFile, { parts: { name: "a" } });
    expect(fetch.mock.calls[0]?.[1]).toMatchObject({ cache: "default", credentials: "same-origin", redirect: "manual" });
  });
  it("hands on how old the Mac's read is, where it says so", async () => {
    expect((await answerTo(json({ ...origin, data: 1, age: 4.2 }))).answer).toEqual({ ok: true, data: 1, age: 4.2 });
    expect((await answerTo(json({ ...origin, data: 1, age: null }))).answer).toEqual({ ok: true, data: 1 });
  });
  it("knows a device that is not paired any more", async () => {
    const { answer } = await answerTo(new Response("no", { status: 401 }));
    expect(answer).toEqual({ ok: false, problem: { kind: "unpaired" } });
  });
  it("notices that the page moved to HTTPS", async () => {
    const response = new Response(null);
    Object.defineProperty(response, "type", { value: "opaqueredirect" });
    const { answer, onMoved } = await answerTo(response);
    expect(answer).toEqual({ ok: false, problem: { kind: "moved" } });
    expect(onMoved).toHaveBeenCalledOnce();
  });
  it("takes no answer it cannot read", async () => {
    for (const response of [new Response("<html>"), json({ data: 1 })]) {
      const { answer, seen } = await answerTo(response);
      expect(answer).toEqual({ ok: false, problem: { kind: "unreached" } });
      expect(seen).toEqual([]);
    }
  });
  it("uses no data of another major version, and still says which build it saw", async () => {
    const { answer, seen } = await answerTo(json({ ...origin, api: 2, build: "new", data: {} }));
    expect(answer).toEqual({ ok: false, problem: { kind: "other-version" } });
    expect(seen).toEqual([{ api: 2, build: "new", boot: "first", restarted: false }]);
  });
  it("tells when the engine started again", async () => {
    const boots = ["first", "first", "second"];
    const { seen, reader } = make(async () => json({ ...origin, boot: boots.shift(), data: {} }));
    for (let turn = 0; turn < 3; turn += 1) await reader.read(getLine, parts);
    expect(seen.map((one) => one.restarted)).toEqual([false, false, true]);
  });
});

describe("the recorded client", () => {
  keepsToThePorts(() => {
    const api = createRecordedApi(ANSWERS);
    const sent = () =>
      Promise.all(api.sent.map(({ body }) => (body instanceof Blob ? textOf(body) : Promise.resolve(body))));
    return { ...api, sent };
  });
});

/** jsdom's Blob has no `text`. */
function textOf(blob: Blob): Promise<string> {
  return new Promise((done) => {
    const reader = new FileReader();
    reader.onload = () => done(String(reader.result));
    reader.readAsText(blob);
  });
}
