import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { HostProvider } from "../host";
import { DrawingFrame } from "./DrawingFrame";

/** What stands in for the browser: who is near the screen, the palette, the channels. */
let near: ((is: boolean) => void)[] = [];
let newLook: (() => void) | null = null;
let channels: { port1: { onmessage: ((event: unknown) => void) | null; postMessage: ReturnType<typeof vi.fn>; close: ReturnType<typeof vi.fn> } }[] = [];

beforeEach(() => {
  [near, newLook, channels] = [[], null, []];
  vi.stubGlobal(
    "IntersectionObserver",
    class {
      constructor(seen: (entries: { isIntersecting: boolean }[]) => void) {
        near.push((isIntersecting) => seen([{ isIntersecting }]));
      }
      observe() {}
      disconnect() {}
    },
  );
  vi.stubGlobal("matchMedia", () => ({
    matches: true,
    addEventListener: (_name: string, changed: () => void) => (newLook = changed),
    removeEventListener: () => (newLook = null),
  }));
  vi.stubGlobal(
    "MessageChannel",
    class {
      port1 = { onmessage: null, postMessage: vi.fn(), close: vi.fn() };
      port2 = {};
      constructor() {
        channels.push(this);
      }
    },
  );
});
afterEach(() => vi.unstubAllGlobals());

const SOURCE = "graph TD; A-->B";
const show = (source = SOURCE, count = 1) => {
  const host = aHost();
  const all = Array.from({ length: count }, (_none, at) => (
    <DrawingFrame key={at} source={source} title={`Drawing ${at}`} />
  ));
  return { host, ...render(<HostProvider value={host}>{all}</HostProvider>) };
};
const frames = () => [...document.querySelectorAll("iframe")];
const come = (at = 0) => act(() => near[at]?.(true));
const load = (frame = frames()[0]) => {
  const posted = vi.fn();
  Object.defineProperty(frame, "contentWindow", { value: { postMessage: posted }, configurable: true });
  act(() => void frame?.dispatchEvent(new Event("load")));
  return posted;
};
const say = (data: unknown, at = 0) => act(() => channels[at]?.port1.onmessage?.({ data }));

describe("a drawing", () => {
  it("has a frame of its own once it is near, with nothing of the page in it", () => {
    show();
    expect(frames()).toEqual([]);
    come();
    const [frame] = frames();
    expect(frame?.getAttribute("sandbox")).toBe("allow-scripts");
    expect(frame?.title).toBe("Drawing 0");
    expect(frame?.getAttribute("src")).toMatch(/^\/app\/drawing\/mermaid-[0-9a-f]{16}\.html$/);
  });
  it("is given one end of a channel, the source and the look, and draws again in a new look", () => {
    show();
    come();
    expect(load()).toHaveBeenCalledWith(null, "*", [expect.anything()]);
    const { port1 } = channels[0] ?? {};
    expect(port1?.postMessage).toHaveBeenCalledWith({
      source: SOURCE,
      look: { dark: true, size: "16px", colours: expect.objectContaining({ ink: "#808080", "group-1": "#808080" }) },
    });
    act(() => newLook?.());
    expect(port1?.postMessage).toHaveBeenCalledTimes(2);
  });
  it("takes the drawing's shape and keeps it, and opens larger on a tap", () => {
    const { host } = show();
    come();
    load();
    say({ width: 300, height: 150 });
    const place = frames()[0]?.parentElement;
    expect(place?.style.aspectRatio).toBe("300 / 150");
    expect(place?.style.maxWidth).toBe("300px");
    fireEvent.click(screen.getByRole("button", { name: "Make the drawing larger" }));
    expect(screen.getByRole("dialog", { name: "The drawing" })).toBeTruthy();
    const larger = frames()[1];
    load(larger);
    say({ width: 900, height: 700 }, 1);
    expect(larger?.parentElement?.style.width).toBe("900px");
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(channels[1]?.port1.close).toHaveBeenCalled();
    void host;
  });
  it("is its source, and says why, where the frame says anything but two numbers", () => {
    show();
    come();
    load();
    say({ failed: true, html: "<b>no</b>" });
    expect(frames()).toEqual([]);
    expect(screen.getByText(/cannot be shown/).textContent).toContain("has a mistake in it");
    expect(screen.getByText(SOURCE).tagName).toBe("PRE");
  });
  it("is its source where no answer comes in five seconds", async () => {
    const { host } = show();
    come();
    load();
    await act(() => host.clock.pass(4900));
    expect(frames()).toHaveLength(1);
    await act(() => host.clock.pass(100));
    expect(screen.getByText(/It took too long/)).toBeTruthy();
  });
  it("is not waited for any more once it answered", async () => {
    const { host } = show();
    come();
    load();
    say({ width: 300, height: 150 });
    await act(() => host.clock.pass(60_000));
    expect(frames()).toHaveLength(1);
  });
  it("is its source where the frame was led to another page", () => {
    show();
    come();
    load();
    load();
    expect(screen.getByText(/cannot be shown/)).toBeTruthy();
  });
  it("has no frame at all where it is too long", () => {
    show("a\n".repeat(500));
    expect(near).toEqual([]);
    expect(screen.getByText(/longer than a drawing may be/)).toBeTruthy();
  });
  it("shares three frames with all the others", () => {
    show(SOURCE, 5);
    for (const at of [0, 1, 2, 3]) come(at);
    expect(frames().map((frame) => frame.title)).toEqual(["Drawing 0", "Drawing 1", "Drawing 2"]);
    act(() => near[0]?.(false));
    expect(frames().map((frame) => frame.title)).toEqual(["Drawing 1", "Drawing 2", "Drawing 3"]);
  });
});
