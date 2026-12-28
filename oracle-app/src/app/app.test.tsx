import { act, fireEvent, render, screen } from "@testing-library/react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import recorded from "../../tests/recorded/meta.json";
import { registry } from "../plugins/registry";
import { hrefOf, pathOf } from "../entities/screens";
import { type Plugin, definePlugin, useHasScreen, useHere, useHost, useQuery } from "../sdk";
import { BUILD } from "../ui/generated/build";
import { ScreenPath } from "../ui/host";
import { Frame } from "./Frame";
import Broken from "./error";
import BrokenFrame from "./global-error";
import Layout, { metadata, viewport } from "./layout";
import NotFound from "./not-found";
import { contributionsOf, installedOf, pagesOf, tabsOf } from "./pages";

const router = { push: vi.fn(), replace: vi.fn(), prefetch: vi.fn() };
let pathname: string | null = "/documents/";
let query = "";
vi.mock("next/navigation", () => ({
  usePathname: () => pathname,
  useRouter: () => router,
  useSearchParams: () => new URLSearchParams(query),
  notFound: () => {
    throw new Error("not found");
  },
}));

const View = () => null;
const plugin = (id: string, path: string) =>
  definePlugin({ id, tabs: [{ title: id, screen: path }], screens: [{ path, title: id, View }] });

describe("the pages", () => {
  it("are the screens of the registry", () => {
    const plugins = [plugin("lines", ""), plugin("books", "books")];
    expect(pagesOf(plugins).map((page) => page.path)).toEqual(["", "books"]);
    expect(tabsOf(plugins)).toEqual([
      { title: "lines", path: "", pages: [""] },
      { title: "books", path: "books", pages: ["books"] },
    ]);
  });
  it("have a front also when no plug-in claims it", () => {
    const plugins = [plugin("books", "books"), plugin("rules", "rules")];
    expect(pagesOf(plugins).map((page) => [page.path, page.title])).toEqual([
      ["", "books"],
      ["books", "books"],
      ["rules", "rules"],
    ]);
    expect(tabsOf(plugins)[0]?.pages).toEqual(["", "books"]);
  });
  it("are on the tab they name, another plug-in's too, and on none where that one is gone", () => {
    const asking = definePlugin({ id: "asking", screens: [{ path: "question", title: "A question", tab: "", View }] });
    const books = definePlugin({
      id: "books",
      tabs: [{ title: "Library", screen: "books" }],
      screens: [
        { path: "books", title: "Library", View },
        { path: "page", title: "A page", tab: "books", View },
        { path: "alone", title: "Alone", tab: null, View },
      ],
    });
    expect(tabsOf([plugin("lines", ""), books, asking]).map(({ pages }) => pages)).toEqual([["", "question"], ["books", "page"]]);
    // The front is lent to the books then; a question is on the lines, and they are not there.
    expect(tabsOf([books, asking]).map(({ pages }) => pages)).toEqual([["", "books", "page"]]);
  });
  it("are known to each other, with what stands beside a document and what opens on a project's screen", () => {
    const [block, one, two] = [{ id: "notes", View }, { id: "ask", words: "Ask", View }, { id: "write", words: "Write", View }];
    const notes = definePlugin({ id: "notes", documentBlocks: [block], projectSheets: [one] });
    const more = definePlugin({ id: "more", projectSheets: [two] });
    expect(contributionsOf([plugin("lines", ""), notes, more])).toEqual({
      screens: [""],
      documentBlocks: [block],
      projectSheets: [one, two],
    });
    expect(contributionsOf([plugin("lines", "")]).projectSheets).toEqual([]);
  });
  it("are none without a plug-in, and never two at one address", () => {
    expect(pagesOf([])).toEqual([]);
    expect(tabsOf([])).toEqual([]);
    expect(() => pagesOf([plugin("a", "x"), plugin("b", "x")])).toThrow("two screens");
  });
  it("are named without slashes and addressed with them", () => {
    expect(["/", "/books/", "/books"].map(pathOf)).toEqual(["", "books", "books"]);
    expect(["", "books"].map((path) => hrefOf(path))).toEqual(["/", "/books/"]);
    expect(hrefOf("books", { of: "a b" })).toBe("/books/?of=a+b");
  });
  it("come from a registry whose ids are the plug-ins' own", () => {
    expect(installedOf(registry).map((one) => one.id)).toEqual(Object.keys(registry));
    expect(() => installedOf({ lines: plugin("books", "") })).toThrow("books under the id lines");
  });
});

describe("the one route", () => {
  const load = async (...plugins: readonly Plugin[]) => {
    vi.resetModules();
    vi.doMock("../plugins/registry", () => ({
      registry: Object.fromEntries(plugins.map((one) => [one.id, one])),
    }));
    const page = await import("./[[...screen]]/page");
    vi.doUnmock("../plugins/registry");
    return page;
  };
  const at = (...path: string[]) => ({ params: Promise.resolve(path.length > 0 ? { screen: path } : {}) });

  it("is built once for every screen", async () => {
    const page = await load(plugin("lines", ""), plugin("books", "books/all"));
    expect(page.dynamicParams).toBe(false);
    expect(page.generateStaticParams()).toEqual([{ screen: [] }, { screen: ["books", "all"] }]);
    expect(await page.generateMetadata(at("books", "all"))).toEqual({ title: "books" });
    for (const [path, stands] of [["", await page.default(at())], ["books/all", await page.default(at("books", "all"))]] as const) {
      // The screen is told its own path, which its query is asked by.
      expect(stands.props.value).toBe(path);
      expect(stands.props.children.type).toBe(View);
    }
    await expect(page.default(at("nowhere"))).rejects.toThrow("not found");
  });
  it("says that nothing is installed where there is no plug-in", async () => {
    const page = await load();
    expect(page.generateStaticParams()).toEqual([{ screen: [] }]);
    expect(await page.generateMetadata(at())).toEqual({});
    expect(renderToStaticMarkup(await page.default(at()))).toContain("No part of the oracle is installed in this page");
  });
});

describe("the frame", () => {
  const fetch = vi.fn();
  beforeEach(() => {
    pathname = "/documents/";
    fetch.mockImplementation(async () => new Response(JSON.stringify({ ...recorded, build: BUILD })));
    vi.stubGlobal("fetch", fetch);
  });
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.clearAllMocks();
  });
  const plugins = [plugin("queues", ""), plugin("documents", "documents")];
  const [tabs, installed] = [tabsOf(plugins), contributionsOf(plugins)];

  it("marks where it is, reads the Mac and shows its warning", async () => {
    render(<Frame tabs={tabs} installed={installed}>text</Frame>);
    expect(screen.getByText("Stale, not updated yet")).toBeTruthy();
    expect(screen.getByRole("link", { current: "page" }).textContent).toBe("documents");
    expect(await screen.findByText(recorded.data.warning)).toBeTruthy();
    expect(fetch.mock.calls[0]?.[0]).toBe("/api/v1/meta");
    expect(screen.getByRole("main").textContent).toBe("text");
  });
  it("lends its screens a way to another one, and reads again when looked at", async () => {
    const Mover = () => {
      const { navigation } = useHost();
      return (
        <>
          <button onClick={() => navigation.go("documents", { page: "a b" })}>With</button>
          <button onClick={() => navigation.go("")}>Without</button>
          <button onClick={() => navigation.instead("")}>Instead</button>
        </>
      );
    };
    render(
      <Frame tabs={tabs} installed={installed}>
        <Mover />
      </Frame>,
    );
    await screen.findByText(recorded.data.warning);
    fireEvent.click(screen.getByText("With"));
    fireEvent.click(screen.getByText("Without"));
    fireEvent.click(screen.getByText("Instead"));
    expect(router.push.mock.calls).toEqual([["/documents/?page=a+b"], ["/"]]);
    expect(router.replace.mock.calls).toEqual([["/"]]);
    await act(async () => void window.dispatchEvent(new Event("online")));
    expect(fetch).toHaveBeenCalledTimes(2);
  });
  it("lends its screens the history of the browser, and what else is there", async () => {
    const seen: unknown[] = [];
    const Asker = () => {
      const here = useHere();
      seen.push(useHasScreen("documents"), useHasScreen("signoff"));
      return <button onClick={() => here.replace({ open: "a" })}>Open</button>;
    };
    render(
      <Frame tabs={tabs} installed={installed}>
        <Asker />
      </Frame>,
    );
    await screen.findByText(recorded.data.warning);
    fireEvent.click(screen.getByText("Open"));
    expect(seen.slice(0, 2)).toEqual([true, false]);
    expect(window.location.search).toBe("?open=a");
    window.history.replaceState(null, "", "/");
  });
  it("tells its screens the query of the address, once there is one", async () => {
    query = "project=a+b&page=3";
    const seen: unknown[] = [];
    const Reader = () => {
      seen.push(useQuery());
      return null;
    };
    render(
      <Frame tabs={tabs} installed={installed}>
        <ScreenPath value="documents">
          <Reader />
        </ScreenPath>
      </Frame>,
    );
    await screen.findByText(recorded.data.warning);
    expect(seen[0]).toBeNull();
    expect(seen.at(-1)).toEqual({ project: "a b", page: "3" });
    query = "";
  });
  it("tells no query to what stands in no screen", () => {
    const Lost = () => <>{JSON.stringify(useQuery())}</>;
    // React says it on the console too.
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    expect(() => render(<Frame tabs={tabs} installed={installed}><Lost /></Frame>)).toThrow("no path around this screen");
    vi.restoreAllMocks();
  });
  it("finds an action again that ran when the page was loaded again", async () => {
    sessionStorage.setItem("oracle.action", "j1");
    const job = { id: "j1", state: "done", ok: true, headline: "Paused", line: "Billing is paused.", why: null, output: "", over: null };
    fetch.mockImplementation(async (address: string) =>
      Response.json({ ...recorded, build: BUILD, ...(address.includes("/job") ? { data: job } : {}) }),
    );
    render(<Frame tabs={tabs} installed={installed}>text</Frame>);
    expect(await screen.findByRole("dialog", { name: "Paused" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Done" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(sessionStorage.getItem("oracle.action")).toBeNull();
  });
  it("goes where a tapped notice leads, unless something is being typed: then it says so and stays", async () => {
    const worker = Object.assign(new EventTarget(), { startMessages: vi.fn() });
    Object.defineProperty(navigator, "serviceWorker", { value: worker, configurable: true });
    const called = (opens: string) => act(async () => void worker.dispatchEvent(new MessageEvent("message", { data: { opens } })));
    const { rerender } = render(<Frame tabs={tabs} installed={installed}><textarea aria-label="Note" /></Frame>);
    await screen.findByText(recorded.data.warning);
    await called("/?stop=a");
    expect(router.push.mock.calls).toEqual([["/?stop=a"]]);
    act(() => screen.getByLabelText("Note").focus());
    await called("/?stop=b");
    expect(router.push).toHaveBeenCalledOnce();
    expect(screen.getByText("Something else asks for you").closest('[role="status"]')).toBeTruthy();
    // It is reached in another way: what asked for it asks no more.
    window.history.replaceState(null, "", "/?stop=b");
    query = "stop=b";
    rerender(<Frame tabs={tabs} installed={installed}><textarea aria-label="Note" /></Frame>);
    expect(screen.queryByText("Something else asks for you")).toBeNull();
    window.history.replaceState(null, "", "/");
    query = "";
    await called("/?stop=b");
    fireEvent.click(screen.getByRole("button", { name: "Not now" }));
    expect(screen.queryByText("Something else asks for you")).toBeNull();
    await called("/?stop=b");
    fireEvent.click(screen.getByRole("button", { name: "Look at it" }));
    expect(router.push.mock.calls.at(-1)).toEqual(["/?stop=b"]);
    expect(screen.queryByText("Something else asks for you")).toBeNull();
    Reflect.deleteProperty(navigator, "serviceWorker");
  });
  it("marks nothing where the address is not known", () => {
    pathname = null;
    render(<Frame tabs={tabs.slice(1)} installed={installed}>text</Frame>);
    expect(screen.queryByRole("link", { current: "page" })).toBeNull();
  });
  it("follows the page to HTTPS, once", async () => {
    const moved = new Response(null);
    Object.defineProperty(moved, "type", { value: "opaqueredirect" });
    fetch.mockResolvedValue(moved);
    // jsdom loads nothing again; it says so on the console.
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    render(<Frame tabs={tabs} installed={installed}>text</Frame>);
    expect(await screen.findByText("The page moved to HTTPS. Opening it there.")).toBeTruthy();
    expect(sessionStorage.getItem("oracle.loadedFor")).toBe("https");
    sessionStorage.clear();
    vi.restoreAllMocks();
  });
});

describe("the pages of the host", () => {
  it("stand in the whole page, in both colours", () => {
    const html = renderToStaticMarkup(<Layout>text</Layout>);
    expect(html).toContain('<html lang="en">');
    for (const { tabs } of installedOf(registry)) for (const { title } of tabs) expect(html).toContain(title);
    expect(viewport.themeColor).toHaveLength(2);
  });
  it("are a home-screen app: the browser asks for the manifest with the device's cookie", () => {
    const { head } = new DOMParser().parseFromString(renderToStaticMarkup(<Layout>text</Layout>), "text/html");
    const manifests = [...head.querySelectorAll('link[rel="manifest"]')];
    expect(manifests.map((one) => one.outerHTML)).toEqual(['<link rel="manifest" href="/manifest.webmanifest" crossorigin="use-credentials">']);
    // Next.js would write one too, and no crossorigin to it.
    expect(metadata.manifest).toBeUndefined();
    expect(metadata).toMatchObject({
      icons: { icon: "/icon-192.png", apple: { url: "/icon-180.png", sizes: "180x180" } },
      appleWebApp: { capable: true, title: "Oracle", statusBarStyle: "default" },
      other: { "apple-mobile-web-app-capable": "yes" },
    });
  });
  it("say what went wrong and what to do, with no style in their markup", () => {
    const reset = vi.fn();
    render(<Broken reset={reset} />);
    fireEvent.click(screen.getByRole("button", { name: "Load it again" }));
    expect(reset).toHaveBeenCalledOnce();
    const html = renderToStaticMarkup(<BrokenFrame reset={reset} />) + renderToStaticMarkup(<NotFound />);
    expect(html).toContain('href="/"');
    expect(html).not.toMatch(/style/);
  });
});
