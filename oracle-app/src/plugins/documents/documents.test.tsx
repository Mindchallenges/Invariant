import { act, fireEvent, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { block, books, change, leaf, need, node, page, paragraph, part, view } from "./tests/a-library";
import { showScreen } from "../../../tests/a-screen";
import { settled } from "../../../tests/hand-clock";
import documents from ".";
import type { NodeRead, PageRead } from "./entities/contract";

const cytoscape = vi.hoisted(() => vi.fn());
vi.mock("cytoscape", () => ({ default: cytoscape }));

const good = (data: unknown) => ({ ok: true, data }) as const;
const refused = (says: string, status = 404) => ({ ok: false, problem: { kind: "refused", says, status } }) as const;
const at = (path: string, query: Record<string, string> = {}) => {
  const asked = new URLSearchParams(query).toString();
  return `GET /api/v1/documents${path}${asked ? `?${asked}` : ""}`;
};
const BILL = { project: "billing", page: "bill" };

/** The browser as far as a page needs it: who is near, what stands at the top, how it scrolled. */
let near: ((is: boolean) => void)[] = [];
let grown: (() => void)[] = [];
let atTop: Element | null = null;
let scrolls: string[] = [];

beforeEach(() => {
  [near, grown, atTop, scrolls] = [[], [], null, []];
  localStorage.clear();
  history.replaceState(null, "", "/app/page/");
  vi.stubGlobal("IntersectionObserver", class {
    constructor(seen: (all: { isIntersecting: boolean }[]) => void) {
      near.push((isIntersecting) => seen([{ isIntersecting }]));
    }
    observe() {}
    disconnect() {}
  });
  vi.stubGlobal("ResizeObserver", class {
    constructor(seen: () => void) {
      grown.push(seen);
    }
    observe() {}
    disconnect() {}
  });
  vi.stubGlobal("matchMedia", () => ({ matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn() }));
  vi.stubGlobal("scrollTo", (_x: number, y: number) => scrolls.push(`to ${y}`));
  vi.stubGlobal("scrollBy", (_x: number, y: number) => scrolls.push(`by ${y}`));
  vi.stubGlobal("CSS", { escape: (text: string) => text });
  document.elementFromPoint = () => atTop;
  Element.prototype.scrollIntoView = function scrollIntoView() {
    scrolls.push(`into ${this.getAttribute("data-places") ?? this.tagName}`);
  };
});
afterEach(() => {
  vi.unstubAllGlobals();
  document.documentElement.style.removeProperty("--sheet-height");
});

type Recorded = Parameters<typeof aHost>[0];

const show = (which: "library" | "page", query: Record<string, string>, recorded: Recorded) =>
  showScreen(documents, which === "library" ? "documents" : "page", { query, host: aHost(recorded) });
const showPage = (more: Partial<PageRead> = {}, recorded: Recorded = {}) =>
  show("page", BILL, { [at("/page", BILL)]: good(page(more)), ...recorded });
const showNodes = (nodes: NodeRead[], more: Partial<PageRead> = {}, needs = {}) =>
  showPage({ shown: part(0, nodes.map((one) => block(one)), { needs }), ...more });
const pass = (host: ReturnType<typeof aHost>, milliseconds: number) => act(() => host.clock.pass(milliseconds));
const tap = async (element: Element) => {
  fireEvent.click(element);
  await act(settled);
};
const link = (name: string | RegExp) => screen.getByRole("link", { name });
/** With the stroke the export's own setting puts before the query. */
const hrefOf = (of: Element | undefined) => of?.getAttribute("href")?.replace(/([a-z])(\?|$)/, "$1/$2");
const button = (name: string | RegExp) => screen.getByRole("button", { name });

it("has a tab, and on it a screen for the library and for a page", () => {
  expect(documents.tabs).toEqual([{ title: "Library", screen: "documents" }]);
  expect(documents.screens.map(({ path, tab }) => [path, tab])).toEqual([["documents", undefined], ["page", "documents"]]);
});

describe("the library", () => {
  const BOOKS = books({
    fresh: [{ project: "billing", name: "Billing", tint: 0, page: "bill", title: "One bill a month", what: "2 points added", when: 900 }],
    more: "and 12 more pages",
    books: [
      { project: "billing", name: "Billing", tint: 0, title: "Billing docs", pages: 3, says: "Decisions and Design", lately: "“Bill” changed today.", why: null },
      { project: "shop", name: "Shop", tint: 6, title: "Shop", pages: 0, says: "", lately: null, why: "This project has no documents to read here." },
    ],
  });
  const hit = (name: string) => ({ page: name, title: `Page ${name}`, heading: "Why", need: null, place: "why", places: 2, named: false, pieces: [{ text: "the ", found: false }, { text: "bill", found: true }] });
  const LEAVES = [leaf("index", { title: "Start" }), leaf("a", { title: "By date", part: "Design" }), leaf("b", { title: "By sum", part: "Design" })];

  it("says that nothing is asked, what is new, and what every project has", async () => {
    await show("library", {}, { [at("")]: good(BOOKS) });
    expect(screen.getByText("No calls for you here.")).toBeTruthy();
    const fresh = link(/One bill a month/);
    expect(fresh.textContent).toMatch(/^Billing, .*ago.*2 points added$/);
    expect(hrefOf(fresh)).toBe("/page/?project=billing&page=bill");
    expect(screen.getByText("and 12 more pages")).toBeTruthy();
    expect(screen.getByText("This project has no documents to read here.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /Shop/ })).toBeNull();
  });
  it("opens a book in place", async () => {
    await show("library", {}, { [at("")]: good(BOOKS), [at("/book", { project: "billing" })]: good({ project: "billing", name: "Billing", tint: 0, title: "Billing docs", leaves: LEAVES }) });
    await tap(button(/Billing/));
    expect(button(/Billing/).getAttribute("aria-expanded")).toBe("true");
    expect(hrefOf(link("Start"))).toBe("/page/?project=billing&page=index");
    const design = screen.getByText("2 pages").closest("details") as HTMLDetailsElement;
    design.open = true;
    fireEvent(design, new Event("toggle"));
    expect(location.search).toBe("?open=billing&part=Design");
    design.open = false;
    fireEvent(design, new Event("toggle"));
    expect(location.search).toBe("?open=billing");
    await tap(button(/Billing/));
    expect(screen.queryByRole("link", { name: "Start" })).toBeNull();
  });
  it("says why a book cannot be opened, and that nothing is new", async () => {
    await show("library", {}, { [at("")]: good({ ...BOOKS, fresh: [], more: null }), [at("/book", { project: "billing" })]: refused("This project is not registered on this Mac.") });
    expect(screen.getByText("Nothing has changed since you last looked.")).toBeTruthy();
    await tap(button(/Billing/));
    expect(screen.getByText("This project is not registered on this Mac.")).toBeTruthy();
  });
  it("gives way to what was found, says how much, and opens a book's hits in place", async () => {
    const rows = [
      { project: "billing", name: "Billing", tint: 0, title: "Billing docs", says: "4 places on 2 pages", hits: [hit("a"), hit("b")] },
      { project: "web", name: "Website", tint: 1, title: "Page c", says: "2 places", hits: [hit("c")] },
    ];
    const { host } = await show("library", {}, { [at("")]: good(BOOKS), [at("/search", { words: "bill" })]: good({ says: "6 places on 3 pages.", rows, why: null }) });
    const field = screen.getByRole("searchbox", { name: "Search both projects" });
    fireEvent.change(field, { target: { value: "b" } });
    expect(screen.getByRole("status").textContent).toBe("Type two letters or more.");
    expect(screen.queryByText("All documents")).toBeNull();
    fireEvent.change(field, { target: { value: "bill" } });
    expect(location.search).toBe("?words=bill");
    expect(screen.getByRole("status").textContent).toBe("Looking for it.");
    await pass(host, 250);
    expect(screen.getByRole("status").textContent).toBe("6 places on 3 pages.");
    expect(hrefOf(link(/Page c/))).toBe("/page/?project=web&page=c&place=why");
    expect(link(/Page c/).querySelector("mark")?.textContent).toBe("bill");
    await tap(button(/4 places on 2 pages/));
    expect(link(/Page b/)).toBeTruthy();
    expect(location.search).toBe("?words=bill&open=billing");
    fireEvent.change(field, { target: { value: "" } });
    expect(screen.getByText("All documents")).toBeTruthy();
    expect(location.search).toBe("");
  });
  it("comes back as far down as it was, by the Back button alone", async () => {
    vi.spyOn(document.documentElement, "scrollHeight", "get").mockReturnValue(5000);
    const first = await show("library", {}, { [at("")]: good(BOOKS) });
    vi.stubGlobal("scrollY", 640);
    fireEvent.click(document.body);
    first.unmount();
    const step: unknown = history.state;
    // Its tab begins a new step of the history, at the top.
    history.pushState(null, "");
    (await show("library", {}, { [at("")]: good(BOOKS) })).unmount();
    expect(scrolls).toEqual([]);
    history.pushState(step, "");
    await show("library", { open: "billing" }, { [at("")]: good(BOOKS), [at("/book", { project: "billing" })]: good({ project: "billing", name: "Billing", tint: 0, title: "x", leaves: LEAVES }) });
    expect(scrolls).toEqual(["to 640"]);
    expect(link("Start")).toBeTruthy();
    vi.restoreAllMocks();
  });
  it("comes back with the words that were typed", async () => {
    const { host } = await show("library", { words: "bill" }, { [at("")]: good(BOOKS) });
    expect((screen.getByRole("searchbox") as HTMLInputElement).value).toBe("bill");
    await pass(host, 250);
    expect(screen.getByText("The Mac did not answer. Trying again.")).toBeTruthy();
  });
  it("says so where nothing can be searched, or read", async () => {
    await show("library", {}, { [at("")]: good({ ...BOOKS, searchable: false, searching: "Searching is not possible on this Mac." }) });
    expect(screen.getByText("Searching is not possible on this Mac.")).toBeTruthy();
    expect(screen.queryByRole("searchbox")).toBeNull();
  });
  it("says that the Mac did not answer", async () => {
    await show("library", {}, {});
    expect(screen.getByRole("status").textContent).toBe("The Mac did not answer. Trying again.");
  });
});

describe("a page's text", () => {
  const text = (said: string) => node("text", said);

  it("draws every kind with what the browser has for it", async () => {
    const { container } = await showNodes([
      node("heading", "Why", { level: "2", places: "why" }),
      paragraph("A title", { title: "yes" }),
      node("paragraph", [text("a "), node("strong", "b"), node("emphasis", "c"), node("literal", "d"), node("superscript", "e"), node("subscript", "f"), node("break")]),
      node("list", [node("item", "one")]),
      node("list", [node("item", "two")], { ordered: "yes", start: "3", numbering: "upperalpha" }),
      node("terms", [node("term", "t"), node("meaning", "m")]),
      node("table", [
        node("paragraph", "Sums"),
        node("row", [node("cell", "Name", { head: "yes" }), node("cell", "Sum", { head: "yes" })]),
        node("row", [node("cell", "May", { head: "yes" }), node("cell", "3", { columns: "2", rows: "x" })]),
      ]),
      node("code", "a = 1", { language: "python" }),
      node("quote", [paragraph("said")]),
      node("note", [paragraph("Mind")], { tone: "warning" }),
      node("section", [paragraph("inner")]),
      node("footnote", [paragraph("small")]),
      node("rule"),
    ]);
    const html = (selector: string) => container.querySelector(selector)?.textContent;
    expect(html("h3[data-places=why]")).toBe("Why");
    expect(["strong", "em", "p code", "sup", "sub"].map(html)).toEqual(["b", "c", "d", "e", "f"]);
    expect([html("ul li"), html("ol[start='3'] li"), html("dt"), html("dd")]).toContain("two");
    expect(html("caption")).toBe("Sums");
    expect(container.querySelectorAll("th[scope=col]")).toHaveLength(2);
    expect(html("th[scope=row]")).toBe("May");
    expect(container.querySelector("td")?.getAttribute("colspan")).toBe("2");
    expect([html("pre code"), html("blockquote"), html("[role=note]")]).toEqual(["a = 1", "said", "Mind"]);
    expect(container.querySelector("article hr")).toBeTruthy();
    expect(screen.getByText("small")).toBeTruthy();
  });
  it("takes no text for markup and no name for its own", async () => {
    const { container } = await showNodes([paragraph("<img src=x onerror=alert(1)>", { places: "root __next" }), node("hologram", "from later"), node("constructor", "odd")]);
    expect(container.querySelector("img")).toBeNull();
    expect(screen.getByText("<img src=x onerror=alert(1)>").id).toBe("");
    expect(screen.getByText("from later")).toBeTruthy();
    expect(screen.getByText("odd")).toBeTruthy();
  });
  it("leads inside, outside, and to nowhere", async () => {
    await showNodes([
      node("paragraph", [
        node("link", "the parts", { leads: "page", page: "parts", place: "top" }),
        node("link", "a need", { leads: "need", page: "parts", need: "C_1", place: "C_1" }),
        node("link", "a site", { leads: "outside", address: "https://example.org/" }),
        node("link", "a trick", { leads: "outside", address: "javascript:alert(1)" }),
        node("link", "gone", { leads: "nowhere" }),
        node("link", "half", { leads: "page" }),
        node("link", "odd", { leads: "toString" }),
      ]),
    ]);
    expect(hrefOf(link("the parts"))).toBe("/page/?project=billing&page=parts&place=top");
    expect(hrefOf(link("a need"))).toBe("/page/?project=billing&page=parts&place=C_1");
    const site = link("a site (opens outside)");
    expect(["href", "target", "rel", "referrerpolicy"].map((name) => site.getAttribute(name))).toEqual(["https://example.org/", "_blank", "noopener noreferrer", "no-referrer"]);
    for (const dead of [/a trick/, /gone/, /half/, /odd/]) expect(screen.getByText(dead).closest("a")).toBeNull();
    expect(screen.getAllByText("(leads nowhere here)")).toHaveLength(4);
  });
  it("shows pictures from the Mac alone, and drawings by who draws them", async () => {
    const { container } = await showNodes([
      node("paragraph", [node("image", "A sum", { image: "s.png" }), node("image", ""), node("image", "Only words")]),
      node("diagram", "graph TD", { language: "mermaid" }),
      node("diagram", "@startuml", { language: "plantuml", image: "l.png", dark: "d.png" }),
      node("diagram", "@startuml x", { language: "plantuml", undrawn: "no-program" }),
    ]);
    expect(screen.getByAltText("A sum").getAttribute("src")).toBe("/api/v1/documents/picture?project=billing&name=s.png");
    expect(screen.getByText("A picture that cannot be shown here.")).toBeTruthy();
    expect(screen.getByText("Only words")).toBeTruthy();
    expect(container.querySelector("source")?.getAttribute("srcset")).toContain("d.png 2x");
    expect(screen.getByText("This drawing cannot be shown. Drawing it needs Java, which is not on this Mac.")).toBeTruthy();
    expect(screen.getByText("@startuml x")).toBeTruthy();
    act(() => near.forEach((come) => come(true)));
    expect(screen.getByTitle("A drawing: One bill a month")).toBeTruthy();
  });
  it("says of a need what it is and how it stands, and keeps its id for who looks", async () => {
    const links = [{ name: "affects", to: [{ id: "C_1", title: "Bills", page: "parts" }, { id: "C_9", title: "C_9", page: null }] }];
    await showNodes([node("need", [paragraph("Because.")], { need: "D_1", places: "D_1" }), node("need", [], { need: "D_2" }), node("need", [paragraph("unknown")], { need: "D_3" })], {}, {
      D_1: need("D_1", { title: "One date", links, fields: [{ name: "area", value: "bills" }] }),
      D_2: need("D_2", { title: "One bill a month", status: null }),
    });
    expect(screen.getByText("Decision, accepted")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "One date", level: 3 })).toBeTruthy();
    // The page is about this one: its head has said it.
    expect(screen.getAllByRole("heading", { name: "One bill a month" })).toHaveLength(1);
    await tap(screen.getByText("Leads to 2 others"));
    expect(hrefOf(link("Bills"))).toBe("/page/?project=billing&page=parts&place=C_1");
    expect(screen.getByText("C_9, not in these documents")).toBeTruthy();
    expect(screen.getByText("D_1").closest("details")).toBeTruthy();
    expect(screen.getByText("unknown")).toBeTruthy();
  });
  it("marks what a draft changed by words too, once for each run", async () => {
    const list = node("list", [node("item", "kept"), node("item", "added")]);
    const { container } = await showPage({
      draft: { session: "s", task: "Bill by date", says: "This is the draft, with its changes marked.", why: null, showing: true },
      shown: part(0, [
        block(paragraph("new a"), { changes: [change("new")] }),
        block(paragraph("new b"), { changes: [change("new")] }),
        block(list, { changes: [change("new", [1]), change("gone", [2], node("item", "taken"))] }),
        block(node("need", [paragraph("text")], { need: "D_1" }), { changes: [change("changed")] }),
        block(node("paragraph", [node("text", "a "), node("text", "b")]), { changes: [change("gone", [1], node("text", "c")), change("new", [1])] }),
      ], { needs: { D_1: need("D_1") } }),
    });
    expect(screen.getAllByText("Marked: new in the draft, not landed yet.")).toHaveLength(2);
    expect(screen.getAllByText("Marked: taken away in the draft, still there in what has landed.")).toHaveLength(1);
    expect(screen.getAllByText("Marked: changed in the draft, not landed yet.")).toHaveLength(1);
    expect([container.querySelector("ins")?.textContent, container.querySelector("del")?.textContent]).toEqual(["b", "c"]);
  });
});

describe("reading a page", () => {
  const long = (number: number) => part(number, [block(paragraph(`part ${number}`, { places: `p${number}` })), block(paragraph(`more ${number}`))]);
  const onPart = (number: number) => ({ [at("/part", { ...BILL, part: String(number), edition: "e1" })]: good(long(number)) });
  const moved = (part_: string, top: number) => {
    const found = document.querySelector(`[data-block="${part_}"]`);
    if (found === null) throw new Error(part_);
    found.getBoundingClientRect = () => ({ top, left: 0, width: 100 }) as DOMRect;
    atTop = found;
  };
  const LANDED = { session: "s", task: "Bill by date", says: "A task under way is changing this page: “Bill by date”.", why: null, showing: false };

  it("says at its head what it is and that nothing is asked", async () => {
    const before = leaf("a", { title: "By date" });
    await showPage({ before, after: leaf("b", { title: "By sum" }), older: "The newest documents are being made readable now.", missing: "1 part cannot be shown here." });
    for (const said of ["Billing, decisions", "Accepted. Last changed yesterday.", "No calls for you here.", "The newest documents are being made readable now.", "1 part cannot be shown here."]) expect(screen.getByText(said)).toBeTruthy();
    const title = screen.getByRole("heading", { level: 2, name: "One bill a month" });
    expect(document.activeElement).toBe(title);
    expect(document.title).toBe("One bill a month");
    expect(scrolls).toEqual(["to 0"]);
    expect(within(screen.getByRole("navigation", { name: "The pages around this one" })).getAllByRole("link").map((one) => one.textContent)).toEqual(["Before thisBy date", "After thisBy sum"]);
    expect(hrefOf(link("All documents"))).toBe("/documents/");
  });
  it("has room for what other features put beside it", async () => {
    const View = ({ project, page: of }: { project: string; page: string }) => <p>{`Notes on ${project}, ${of}`}</p>;
    const host = { ...aHost({ [at("/page", BILL)]: good(page()) }), installed: { screens: [], documentBlocks: [{ id: "notes", View }], projectSheets: [] } };
    await showScreen(documents, "page", { query: BILL, host });
    expect(screen.getByText("Notes on billing, bill")).toBeTruthy();
  });
  it("shows its title once", async () => {
    await showNodes([node("heading", "One bill a month", { level: "1", places: "top" }), paragraph("text")]);
    expect(screen.getAllByText("One bill a month")).toHaveLength(1);
  });
  it("reads on when its end comes near, before when asked, and holds still meanwhile", async () => {
    const shown = { [at("/page", { ...BILL, place: "p7" })]: good(page({ parts: 20, shown: long(7) })) };
    await show("page", { ...BILL, place: "p7" }, { ...shown, ...onPart(6), ...onPart(8) });
    expect(scrolls).toEqual(["into p7"]);
    expect((document.activeElement as HTMLElement).dataset["places"]).toBe("p7");
    moved("7.1", 10);
    fireEvent.scroll(window);
    await act(async () => near.at(-1)?.(true));
    await act(settled);
    expect(screen.getByText("part 8")).toBeTruthy();
    const above = document.querySelector('[data-block="7.1"]');
    if (above) above.getBoundingClientRect = () => ({ top: 310, left: 0, width: 100 }) as DOMRect;
    await tap(button("Earlier in this page"));
    expect(screen.getByText("part 6")).toBeTruthy();
    expect(scrolls.at(-1)).toBe("by 300");
    expect(grown.length).toBeGreaterThan(0);
  });
  it("holds still too where a drawing above finds its size while the reader scrolls", async () => {
    await showPage({ shown: long(0) });
    vi.stubGlobal("scrollY", 500);
    moved("0.1", 10);
    fireEvent.scroll(window);
    // In one frame: they went up by 100, and what is above grew by 69. A browser says the first first.
    vi.stubGlobal("scrollY", 400);
    moved("0.1", 179);
    scrolls = [];
    vi.stubGlobal("scrollBy", (_x: number, y: number) => {
      scrolls.push(`by ${y}`);
      vi.stubGlobal("scrollY", window.scrollY + y);
      moved("0.1", 179 - y);
    });
    fireEvent.scroll(window);
    expect(scrolls).toEqual(["by 69"]);
    act(() => grown.forEach((look) => look()));
    fireEvent.scroll(window);
    expect(scrolls).toEqual(["by 69"]);
  });
  it("holds still where the page gets shorter and the browser goes back to its end", async () => {
    await showPage({ shown: long(0) });
    const whole = vi.spyOn(document.documentElement, "scrollHeight", "get").mockReturnValue(9000);
    vi.stubGlobal("scrollY", 5000);
    moved("0.1", 10);
    fireEvent.scroll(window);
    whole.mockReturnValue(3000);
    vi.stubGlobal("scrollY", 3000);
    moved("0.1", -990);
    scrolls = [];
    fireEvent.scroll(window);
    expect(scrolls).toEqual(["by -1000"]);
    whole.mockRestore();
  });
  it("holds what stands under a drawing that is half above the screen and finds its size", async () => {
    await showPage({ shown: long(0) });
    moved("0.1", 30);
    moved("0.0", -40);
    fireEvent.scroll(window);
    scrolls = [];
    moved("0.1", 99);
    act(() => grown.forEach((look) => look()));
    expect(scrolls).toEqual(["by 69"]);
  });
  it("says where it could not read on", async () => {
    await showPage({ parts: 3, shown: long(1) });
    await tap(button("Further in this page"));
    expect(screen.getByText("The Mac did not answer, so this is not all of the page.")).toBeTruthy();
    await tap(button("Earlier in this page"));
    expect(screen.getByText("The Mac did not answer, so this is not all of the page.")).toBeTruthy();
  });
  it("keeps the place in the address and in the browser, and offers it the next time", async () => {
    vi.useFakeTimers();
    try {
      const pageAt = { [at("/page", BILL)]: good(page({ parts: 2, shown: long(0) })), [at("/page", { ...BILL, place: "p0" })]: good(page({ parts: 2, shown: long(0) })) };
      const first = await show("page", BILL, pageAt);
      moved("0.1", -40);
      fireEvent.scroll(window);
      act(() => void vi.advanceTimersByTime(300));
      expect(location.search).toBe("?project=billing&page=bill&place=p0");
      // A tap that leads away notes the last movement first.
      moved("0.1", -90);
      fireEvent.scroll(window);
      fireEvent.click(document.body);
      expect(localStorage.getItem("oracle.library.read")).toContain('"offset":90');
      first.unmount();
      atTop = null;
      await show("page", BILL, pageAt);
      scrolls = [];
      await tap(button("Go on where you were"));
      expect(scrolls).toEqual(["by 90"]);
      expect(screen.queryByRole("button", { name: "Go on where you were" })).toBeNull();
    } finally {
      vi.useRealTimers();
    }
  });
  it("moves inside the page without the Mac, and to another with a step of its own", async () => {
    const inside = node("paragraph", [node("link", "down", { leads: "page", page: "bill", place: "low" }), node("link", "away", { leads: "page", page: "parts" })]);
    const { host } = await showNodes([inside, paragraph("there", { places: "low" })]);
    const { length } = history;
    await tap(link("down"));
    expect([scrolls.at(-1), location.search, history.length]).toEqual(["into low", "?project=billing&page=bill&place=low", length + 1]);
    expect(screen.getByText("there")).toBe(document.activeElement);
    fireEvent.click(link("away"), { metaKey: true });
    expect(location.search).toContain("place=low");
    await tap(link("away"));
    expect(location.search).toBe("?project=billing&page=parts");
    act(() => host.address.became("project=billing&page=bill&place=low"));
    scrolls = [];
    act(() => host.address.became("project=billing&page=bill"));
    await act(settled);
    expect(scrolls).toEqual(["to 0"]);
  });
  it("shows a task's draft and the way back", async () => {
    const drafted = { ...BILL, draft: "s" };
    const { host } = await showPage({ draft: LANDED }, { [at("/page", drafted)]: good(page({ edition: "d1", draft: { ...LANDED, says: "This is the draft, with its changes marked.", showing: true } })) });
    expect(screen.getByText(LANDED.says)).toBeTruthy();
    expect(hrefOf(link("Show the draft"))).toBe("/page/?project=billing&page=bill&draft=s");
    act(() => host.address.became("project=billing&page=bill&draft=s"));
    await act(settled);
    expect(screen.getByText("This is the draft, with its changes marked.")).toBeTruthy();
    expect(hrefOf(link("Show what has landed"))).toBe("/page/?project=billing&page=bill");
    await pass(host, 6000);
    expect(host.sent).toEqual([]);
  });
  it("tells the Mac what was looked at, and offers what is newer", async () => {
    const recorded = { [at("/page", BILL)]: good(page()) } as Record<string, ReturnType<typeof good>>;
    const { host } = await show("page", BILL, recorded);
    await pass(host, 5000);
    expect(host.sent).toEqual([{ address: "/api/v1/documents/looked", body: { ...BILL, edition: "e1" } }]);
    recorded[at("/page", BILL)] = good(page({ edition: "e2", title: "One bill a week" }));
    // Somebody is back at the page: it is not waited for its next look.
    await act(async () => (host.returned(), await settled()));
    expect(screen.getByText("These documents are newer now.")).toBeTruthy();
    await tap(button("Show the newest"));
    expect(screen.getByRole("heading", { name: "One bill a week" })).toBeTruthy();
  });
  it("has its chapters behind a button, or beside it where there is room", async () => {
    const leaves = [leaf("index", { title: "Start" }), leaf("bill", { title: "One bill a month", part: "Decisions" }), leaf("c", { title: "Later", part: "Decisions", depth: 3 })];
    const recorded = { [at("/book", { project: "billing" })]: good({ project: "billing", name: "Billing", tint: 0, title: "x", leaves }) };
    const contents = [{ title: "One bill", depth: 1, part: 0, place: null }, { title: "Why", depth: 2, part: 0, place: "why" }, { title: "Deep", depth: 3, part: 0, place: "deep" }];
    const { unmount } = await showPage({ contents, parts: 2 }, recorded);
    await tap(button("Chapters"));
    const sheet = screen.getByRole("dialog", { name: "Chapters" });
    expect(within(sheet).getByRole("link", { name: "One bill a month" }).getAttribute("aria-current")).toBe("page");
    await tap(within(sheet).getByRole("link", { name: "Why" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    unmount();
    document.documentElement.style.setProperty("--sheet-height", "100%");
    await showPage({ contents }, recorded);
    act(() => void window.dispatchEvent(new Event("resize")));
    await act(settled);
    expect(within(screen.getByRole("navigation", { name: "Chapters" })).getByRole("link", { name: "Later" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Chapters" })).toBeNull();
  });
  it("is searched whole by the Mac, not only what is on the screen", async () => {
    const hits = [{ page: "bill", title: "One bill", heading: "Why", need: null, place: "low", places: 1, named: false, pieces: [{ text: "rent", found: true }] }];
    const { host } = await showPage({ parts: 9 }, {
      [at("/search", { ...BILL, words: "rent" })]: good({ says: "1 place on 1 page.", rows: [{ project: "billing", name: "Billing", tint: 0, title: "One bill", says: "1 place", hits }], why: null }),
      [at("/page", { ...BILL, place: "low" })]: good(page({ parts: 9, shown: part(4, [block(paragraph("the rent", { places: "low" }))]) })),
    });
    await tap(button("Search this page"));
    fireEvent.change(screen.getByRole("searchbox"), { target: { value: "rent" } });
    await pass(host, 250);
    await tap(link("Why: rent"));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(scrolls.at(-1)).toBe("into low");
  });
  it("says why there is no page, and names one where the address does not", async () => {
    const { unmount } = await show("page", BILL, { [at("/page", BILL)]: refused("There is no such page in these documents.") });
    expect(screen.getByText("There is no such page in these documents.")).toBeTruthy();
    expect(link("All documents")).toBeTruthy();
    unmount();
    await show("page", {}, {});
    expect(screen.getByText("No calls for you here: the address names no document.")).toBeTruthy();
  });
});

describe("what a decision changes", () => {
  /** What was drawn, and what each box was made to look like since. */
  const made: { elements: { data: Record<string, unknown>; position?: { x: number; y: number } }[]; classes: Map<unknown, Set<string>>; destroy: () => void }[] = [];
  beforeEach(() => {
    made.length = 0;
    cytoscape.mockImplementation(({ elements }: { elements: (typeof made)[number]["elements"] }) => {
      const classes = new Map<unknown, Set<string>>();
      const destroy = vi.fn();
      made.push({ elements, classes, destroy });
      const boxes = elements.filter(({ data }) => data["kind"] === "part").map(({ data }) => ({
        data: (name: string) => data[name],
        toggleClass(name: string, on: boolean) {
          const its = classes.get(data["of"]) ?? new Set();
          classes.set(data["of"], on ? its.add(name) : (its.delete(name), its));
        },
      }));
      return { batch: (work: () => void) => work(), nodes: () => boxes, style: vi.fn(), destroy };
    });
    vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockReturnValue(354);
    vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue({ font: "", measureText: (text: string) => ({ width: text.length * 8 }) } as never);
  });
  afterEach(() => vi.restoreAllMocks());

  const asked = { project: "billing", need: "D_1" };
  const showView = async (shown = view(), more: Recorded = {}) => {
    const result = await showPage(
      { view: "D_1", shown: part(0, [block(node("need", [paragraph("text")], { need: "D_1" }))], { needs: { D_1: need("D_1") } }) },
      { [at("/view", asked)]: good(shown), ...more },
    );
    await act(() => vi.waitFor(() => expect(made.length).toBeGreaterThan(0)));
    return result;
  };
  const classesOf = (id: string) => [...(made.at(-1)?.classes.get(id) ?? [])];

  it("is drawn, and listed with the same parts", async () => {
    const { container, unmount } = await showView();
    expect(screen.getByRole("heading", { name: "What this decision changes" })).toBeTruthy();
    expect(screen.getByRole("img", { name: "The two parts this decision changes. Tap one." })).toBeTruthy();
    const labels = made[0]?.elements.filter(({ data }) => data["kind"] === "part").map(({ data }) => [data["label"], data["shape"]]);
    expect(labels).toEqual([["Bills", "round-rectangle"], ["Dates", "bottom-round-rectangle"], ["Letters", "rectangle"]]);
    expect(within(container.querySelector("figure") as HTMLElement).getAllByRole("button").map((one) => one.textContent)).toHaveLength(3);
    expect(document.querySelectorAll("style")).toHaveLength(0);
    unmount();
    expect(made[0]?.destroy).toHaveBeenCalled();
  });
  it("marks the same part wherever it is tapped, and says what it is", async () => {
    await showView();
    await tap(button(/^Bills/));
    expect(button(/^Bills/).getAttribute("aria-pressed")).toBe("true");
    expect([classesOf("C_1"), classesOf("C_2"), classesOf("C_3")]).toEqual([["picked"], [], ["away"]]);
    expect(screen.getByRole("status").textContent).toBe("Bills. 2 of the 3 points in this decision touch it.Open its page");
    expect(hrefOf(screen.getAllByRole("link", { name: "Open its page" })[0])).toBe("/page/?project=billing&page=parts&need=C_1&place=C_1");

    const box = made[0]?.elements.find(({ data }) => data["of"] === "C_3");
    const drawing = screen.getByRole("img");
    fireEvent.click(drawing, { clientX: (box?.position?.x ?? 0) + 1, clientY: (box?.position?.y ?? 0) + 1 });
    expect(button(/^Letters/).getAttribute("aria-pressed")).toBe("true");
    expect(classesOf("C_3")).toEqual(["picked"]);
    fireEvent.click(drawing, { clientX: 0, clientY: 0 });
    expect(screen.getByRole("status").textContent).toContain("Tap one.");
  });
  it("opens a group where the parts are too many to draw", async () => {
    const folded = view({ parts: [], groups: [{ id: "g", title: "Parts", tint: 1 }, { id: "h", title: "Host", tint: 2 }], folded: [{ group: "g", count: 40, says: "Parts, 40" }, { group: "h", count: 12, says: "Host, 12" }], says: "The 52 parts this decision changes. Tap a group." });
    await showView(folded, { [at("/view", { ...asked, group: "h" })]: good(view({ more: "2 are drawn, the list has all 3.", parts: view().parts.map((one, n) => ({ ...one, drawn: n < 2 })) })) });
    expect(made[0]?.elements.filter(({ data }) => data["kind"] === "folded").map(({ data }) => data["label"])).toEqual(["Parts, 40", "Host, 12"]);
    await tap(button("Host, 12"));
    expect(screen.getByText(/2 are drawn, the list has all 3\./)).toBeTruthy();
    await act(() => vi.waitFor(() => expect(made).toHaveLength(2)));
    expect(made[1]?.elements.filter(({ data }) => data["kind"] === "part").map(({ data }) => data["label"])).toEqual(["Bills", "Dates"]);
    await tap(button(/^Letters/));
    expect(screen.getByRole("status").textContent).toContain("Letters.");
    await tap(button("Show all groups"));
    expect(button("Parts, 40")).toBeTruthy();
  });
  it("is not there where nothing is linked", async () => {
    await showPage({ view: "D_1", shown: part(0, [block(node("need", [paragraph("text")], { need: "D_1" }))]) }, { [at("/view", asked)]: refused("There is nothing to draw here.") });
    expect(document.querySelector("figure")).toBeNull();
    expect(screen.queryByText("There is nothing to draw here.")).toBeNull();
  });
});
