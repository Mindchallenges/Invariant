import { afterEach, beforeEach, expect, it, vi } from "vitest";

const page = { onmessage: null as ((event: { data: unknown }) => unknown) | null, postMessage: vi.fn() };
const mermaid = { initialize: vi.fn(), render: vi.fn() };
const look = { dark: true, size: "16px", colours: { ink: "#fff", bg: "#000" } };
const settled = () => new Promise((done) => setTimeout(done, 0));

const hand = (ports: unknown[], source: unknown = window.parent) =>
  window.dispatchEvent(Object.assign(new Event("message"), { ports, source }));

beforeEach(async () => {
  vi.resetModules();
  vi.clearAllMocks();
  page.onmessage = null;
  document.body.innerHTML = '<div id="drawing"></div>';
  Object.defineProperty(document, "fonts", { value: { load: vi.fn(async () => []) }, configurable: true });
  vi.stubGlobal("mermaid", mermaid);
  // jsdom draws no SVG, so it has no view box to ask.
  Object.defineProperty(SVGSVGElement.prototype, "viewBox", {
    value: { baseVal: { width: 300.2, height: 99.5 } },
    configurable: true,
  });
  // @ts-expect-error it is the frame's own script, and exports nothing
  await import("../scripts/frame/inside.js");
});
afterEach(() => vi.unstubAllGlobals());

it("listens to the page around it, and to its channel alone after that", () => {
  hand([]);
  hand([page], null);
  expect(page.onmessage).toBeNull();
  hand([page]);
  const first = page.onmessage;
  expect(first).not.toBeNull();
  hand([{ ...page }]);
  expect(page.onmessage).toBe(first);
});

it("draws with settings no drawing may change, and answers with its size", async () => {
  mermaid.render.mockResolvedValue({ svg: "<svg></svg>" });
  hand([page]);
  page.onmessage?.({ data: { source: "graph TD", look } });
  await settled();
  const [settings] = mermaid.initialize.mock.calls[0] ?? [];
  expect(settings).toMatchObject({ securityLevel: "strict", htmlLabels: false, theme: "base", maxTextSize: 20_000 });
  expect(settings.themeVariables).toMatchObject({ darkMode: true, primaryTextColor: "#fff", fontSize: "16px" });
  for (const name of ["securityLevel", "secure", "htmlLabels", "theme", "themeVariables", "themeCSS", "maxTextSize"]) {
    expect(settings.secure).toContain(name);
  }
  expect(page.postMessage.mock.calls).toEqual([[{ width: 301, height: 100 }]]);
});

it("leaves no link that could lead the frame away", async () => {
  mermaid.render.mockResolvedValue({
    svg: '<svg><a href="https://example.org" xlink:href="https://example.org" class="b"><text>go</text></a><image href="https://example.org/a.png"/><use href="#end"/></svg>',
  });
  hand([page]);
  page.onmessage?.({ data: { source: "graph TD", look } });
  await settled();
  expect(document.querySelector("a")?.getAttributeNames()).toEqual(["class"]);
  expect(document.querySelector("a")?.textContent).toBe("go");
  expect(document.querySelector("image")?.hasAttribute("href")).toBe(false);
  expect(document.querySelector("use")?.getAttribute("href")).toBe("#end");
});

it("says that it failed and nothing more", async () => {
  mermaid.render.mockRejectedValue(new Error("secret"));
  hand([page]);
  page.onmessage?.({ data: { source: "no", look } });
  await settled();
  expect(page.postMessage.mock.calls).toEqual([[{ failed: true }]]);
});

it("shows only the newest of two drawings", async () => {
  const late: ((drawn: { svg: string }) => void)[] = [];
  mermaid.render.mockImplementation(() => new Promise((done) => late.push(done)));
  hand([page]);
  page.onmessage?.({ data: { source: "a", look } });
  page.onmessage?.({ data: { source: "b", look } });
  await settled();
  late[1]?.({ svg: '<svg id="b"></svg>' });
  late[0]?.({ svg: '<svg id="a"></svg>' });
  await settled();
  expect(document.querySelector("svg")?.id).toBe("b");
  expect(page.postMessage).toHaveBeenCalledTimes(1);
});
