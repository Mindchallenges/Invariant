import { expect, it } from "vitest";
import { aHost } from "../../../../tests/a-host";
import { type Answer, answered, failed } from "../../../sdk/entities";
import { aQuestion } from "../tests/a-question";
import { createDrawing } from "./picture";
import type { Files } from "../../../sdk/use-cases";
import type { Pictures } from "./ports";

const FILES = "/api/v1/questions/q1/files";
const [small, large] = aQuestion().attached;
if (small === undefined || large === undefined) throw new Error("two pictures");

function start(says: Record<string, Answer<unknown>> = {}) {
  const { sender, sent } = aHost(says);
  const [asked, made]: [string[], unknown[]] = [[], []];
  const gone = new Set<string>();
  const pictures: Pictures = {
    read: async (file) => (file.size === 0 ? null : file.type === "agents" ? { width: 300, height: 200 } : { width: 40, height: 30 }),
    bytes: async (picture, marks) => (made.push([picture.width, marks.length]), new Blob(["x"], { type: "image/jpeg" })),
  };
  const files: Files = {
    async read(_route, { parts = {} } = {}) {
      const file = parts["file"] ?? "";
      asked.push(file);
      return gone.has(file) ? failed({ kind: "refused", says: "Gone.", status: 404 }) : answered(new Blob(["x"], { type: "agents" }));
    },
  };
  const drawing = createDrawing({ id: "q1", sender, files, pictures });
  return { drawing, sent, asked, made, gone, state: drawing.state };
}
const kept = answered({ file: "f1", type: "jpeg", width: 40, height: 30 });

it("opens a picture of the agent's to draw on, and sends it with what it is drawn on", async () => {
  const one = start({ [`POST ${FILES}?over=small`]: kept });
  await one.drawing.on(small);
  expect(one.state()).toMatchObject({ on: "small", picture: { width: 300 }, step: "ready" });
  expect(one.drawing.canSend()).toBe(false);
  one.drawing.draw((marks) => [...marks, { kind: "line", points: [[0, 0]] }]);
  expect(one.drawing.canSend()).toBe(true);
  expect(await one.drawing.send()).toEqual({ file: "f1", kind: "drawing" });
  expect([one.made, one.sent.map((each) => each.address)]).toEqual([[[300, 1]], [`${FILES}?over=small`]]);
  expect(one.state()).toMatchObject({ marks: [], step: "ready" });
});

it("takes a photo, drawn on or not, which is on nothing of the agent's", async () => {
  const one = start({ [`POST ${FILES}`]: kept });
  await one.drawing.take(new Blob(["photo"]));
  expect(one.state()).toMatchObject({ on: "photo", picture: { width: 40 } });
  expect(await one.drawing.send()).toEqual({ file: "f1", kind: "photo" });
  expect(one.state()).toMatchObject({ on: null, picture: null });
});

it("keeps what is drawn on each picture while another is looked at", async () => {
  const one = start();
  await one.drawing.on(small);
  one.drawing.draw(() => [{ kind: "words", text: "a", at: [0.5, 0.5] }]);
  await one.drawing.on(large);
  expect(one.state().marks).toEqual([]);
  await one.drawing.on(small);
  expect([one.state().marks.length, one.drawing.isTouched()]).toEqual([1, true]);
  expect(one.asked).toHaveLength(3);
});

it("says what cannot be read, and leaves what is there", async () => {
  const one = start();
  await one.drawing.on(small);
  await one.drawing.take(new Blob([]));
  expect(one.state()).toMatchObject({ on: "small", step: "ready", fault: { kind: "not-read" } });
  one.gone.add("large");
  await one.drawing.on(large);
  expect(one.state()).toMatchObject({ on: "small", fault: { kind: "gone" } });
});

it("keeps the drawing where it was not sent, and sends it once", async () => {
  const says: Record<string, Answer<unknown>> = {};
  const one = start(says);
  await one.drawing.on(small);
  one.drawing.draw(() => [{ kind: "words", text: "a", at: [0.5, 0.5] }]);
  const [first, second] = [one.drawing.send(), one.drawing.send()];
  expect(one.state().step).toBe("sending");
  expect(await Promise.all([first, second])).toEqual([null, null]);
  expect(one.sent).toHaveLength(1);
  expect(one.state()).toMatchObject({ step: "ready", marks: [{ text: "a" }], fault: { kind: "unreached" } });
  says[`POST ${FILES}?over=small`] = failed({ kind: "refused", says: "This picture is too large.", status: 413 });
  await one.drawing.send();
  expect(one.state().fault).toMatchObject({ says: "This picture is too large." });
});

it("shows the picture that was asked for last", async () => {
  const one = start();
  await Promise.all([one.drawing.on(small), one.drawing.on(large)]);
  expect(one.state().on).toBe("large");
});

it("says so where the browser makes no file of it", async () => {
  const { sender, files } = aHost({});
  const pictures: Pictures = { read: async () => ({ width: 1, height: 1 }), bytes: async () => null };
  const drawing = createDrawing({ id: "q1", sender, files, pictures });
  await drawing.take(new Blob(["x"]));
  expect(await drawing.send()).toBeNull();
  expect(drawing.state().fault).toEqual({ kind: "not-made" });
});
