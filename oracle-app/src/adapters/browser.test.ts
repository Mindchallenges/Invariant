import { afterEach, describe, expect, it, vi } from "vitest";
import { browserHere, placeUnder } from "./address";
import { browserPage, onReturn } from "./browser-page";
import { browserClock } from "./clock";
import { createKept, createStored } from "./kept";
import { lookOfPage, onNewLook } from "./look";

afterEach(() => {
  vi.restoreAllMocks();
  vi.useRealTimers();
  sessionStorage.clear();
  localStorage.clear();
  document.body.replaceChildren();
});

it("knows where the app stands, below where it is served", () => {
  window.history.replaceState(null, "", "/app/task/?key=a+b");
  expect(placeUnder("/app")).toEqual({ path: "/task/", query: { key: "a b" } });
  window.history.replaceState(null, "", "/");
  expect(placeUnder("/app")).toEqual({ path: "/", query: {} });
});

describe("the page", () => {
  it("knows whether a field has the keyboard", () => {
    document.body.innerHTML = "<button>Go</button><textarea></textarea>";
    document.querySelector("button")?.focus();
    expect(browserPage.typing()).toBe(false);
    document.querySelector("textarea")?.focus();
    expect(browserPage.typing()).toBe(true);
  });
  it("takes no ring, box or button for a field: nothing is lost with them", () => {
    const typing = (html: string) => {
      document.body.innerHTML = html;
      document.querySelector<HTMLElement>("input, select, [contenteditable]")?.focus();
      return browserPage.typing();
    };
    expect(["radio", "checkbox", "button", "submit", "file"].map((type) => typing(`<input type="${type}">`))).toEqual(Array(5).fill(false));
    expect(["<input>", '<input type="search">', "<select></select>", '<p contenteditable tabindex="0"></p>'].map(typing)).toEqual(Array(4).fill(true));
  });
  it("remembers what it was loaded again for", () => {
    expect(browserPage.loadedFor()).toBeNull();
    expect(browserPage.rememberLoadedFor("new")).toBe(true);
    expect(browserPage.loadedFor()).toBe("new");
  });
  it("says so where the browser keeps nothing", () => {
    const refuse = () => {
      throw new DOMException("denied");
    };
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(refuse);
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(refuse);
    expect(browserPage.loadedFor()).toBeNull();
    expect(browserPage.rememberLoadedFor("new")).toBe(false);
  });
  it("calls back when it is looked at again or the network is back, until it is left", () => {
    const back = vi.fn();
    const leave = onReturn(back);
    const shown = vi.spyOn(document, "visibilityState", "get").mockReturnValue("hidden");
    document.dispatchEvent(new Event("visibilitychange"));
    expect(back).not.toHaveBeenCalled();
    shown.mockReturnValue("visible");
    document.dispatchEvent(new Event("visibilitychange"));
    window.dispatchEvent(new Event("online"));
    expect(back).toHaveBeenCalledTimes(2);
    leave();
    document.dispatchEvent(new Event("visibilitychange"));
    window.dispatchEvent(new Event("online"));
    expect(back).toHaveBeenCalledTimes(2);
  });
});

describe("the clock", () => {
  it("runs what is due and nothing that was taken back", () => {
    vi.useFakeTimers({ now: 5000 });
    const [once, never, often] = [vi.fn(), vi.fn(), vi.fn()];
    browserClock.after(10, once);
    browserClock.after(10, never)();
    const stop = browserClock.every(10, often);
    vi.advanceTimersByTime(30);
    stop();
    vi.advanceTimersByTime(30);
    expect([once, never, often].map((one) => one.mock.calls.length)).toEqual([1, 0, 3]);
    expect(browserClock.now()).toBe(5060);
  });
});

describe("what is kept", () => {
  it("goes with the tab, or stays for good, as whoever made it said", () => {
    const [typed, read] = [createKept("a"), createStored("a")];
    expect([typed.write("letters"), read.write("page 3")]).toEqual([true, true]);
    expect([sessionStorage.getItem("a"), localStorage.getItem("a")]).toEqual(["letters", "page 3"]);
    expect([typed.write(null), typed.read(), read.read()]).toEqual([true, null, "page 3"]);
  });
  it("is nothing where the browser has no store at all", () => {
    vi.spyOn(window, "localStorage", "get").mockImplementation(() => {
      throw new DOMException("denied", "SecurityError");
    });
    expect([createStored("a").write("b"), createStored("a").read()]).toEqual([false, null]);
  });
});

describe("the history", () => {
  it("has a step for what is opened and none for what is said better", () => {
    const { length } = history;
    browserHere.push({ project: "/x/billing", page: "a b" });
    expect([location.search, history.length]).toEqual(["?project=%2Fx%2Fbilling&page=a+b", length + 1]);
    browserHere.replace({ page: "c" });
    expect([location.search, history.length]).toEqual(["?page=c", length + 1]);
    const back = vi.spyOn(history, "back").mockImplementation(() => undefined);
    browserHere.back();
    expect(back).toHaveBeenCalledOnce();
  });
  it("bears a browser that takes no more steps for now", () => {
    vi.spyOn(history, "replaceState").mockImplementation(() => {
      throw new DOMException("too many", "SecurityError");
    });
    expect(() => browserHere.replace({ page: "d" })).not.toThrow();
  });
});

describe("the look", () => {
  const device = { matches: true, addEventListener: vi.fn(), removeEventListener: vi.fn() };
  it("is the tokens' own, read when it is asked for, and something to be seen without them", () => {
    vi.stubGlobal("matchMedia", () => device);
    const { style } = document.documentElement;
    expect(lookOfPage().colour("main")).toBe("#808080");
    for (const [name, value] of [["color-main", "gold"], ["font-sans", "Overpass"], ["type-title", "27px"]]) style.setProperty(`--${name}`, value ?? "");
    const look = lookOfPage();
    expect([look.dark, look.colour("main"), look.family, look.pixels("type-title"), look.pixels("type-none")]).toEqual([true, "gold", "Overpass", 27, 16]);
    document.documentElement.removeAttribute("style");
  });
  it("tells when the device changes it, until it is left", () => {
    vi.stubGlobal("matchMedia", () => device);
    const changed = vi.fn();
    onNewLook(changed)();
    expect(device.addEventListener).toHaveBeenCalledWith("change", changed);
    expect(device.removeEventListener).toHaveBeenCalledWith("change", changed);
    vi.unstubAllGlobals();
  });
});
