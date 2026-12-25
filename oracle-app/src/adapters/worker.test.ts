import { afterEach, expect, it, vi } from "vitest";
import { onCalled } from "./worker";

afterEach(() => void Reflect.deleteProperty(navigator, "serviceWorker"));

const withWorker = () => {
  const worker = Object.assign(new EventTarget(), { startMessages: vi.fn() });
  Object.defineProperty(navigator, "serviceWorker", { value: worker, configurable: true });
  return { worker, say: (data: unknown) => worker.dispatchEvent(new MessageEvent("message", { data })) };
};

it("hands on the address a tapped notice names, until it is left", () => {
  const { worker, say } = withWorker();
  const then = vi.fn();
  const leave = onCalled(then);
  expect(worker.startMessages).toHaveBeenCalledOnce();
  say({ opens: "/app/task/?key=a" });
  leave();
  say({ opens: "/app/" });
  expect(then.mock.calls).toEqual([["/app/task/?key=a"]]);
});

it("passes over what is no address", () => {
  const { say } = withWorker();
  const then = vi.fn();
  onCalled(then);
  for (const data of [null, "opens", {}, { opens: 3 }]) say(data);
  expect(then).not.toHaveBeenCalled();
});

it("hears nothing where the browser has no worker", () => {
  expect(() => onCalled(vi.fn())()).not.toThrow();
});
