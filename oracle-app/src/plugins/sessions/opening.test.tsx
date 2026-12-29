import { act, fireEvent, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import { settled } from "../../../tests/hand-clock";
import { OpenProjectSheet, ProjectSheetButtons, definePlugin, useHere, useQuery } from "../../sdk";
import sessions from ".";
import type { NewTalk, Opened, Opening, OpeningPlan } from "./entities/contract";
import { UNREACHED, answered, refused } from "./tests/a-task";
import recorded from "./tests/opening.json";

/** What the engine really answers, written by `python -m opening_recorded`. */
const CAN = recorded.talk as unknown as Readonly<Record<string, NewTalk>>;
const PLANS = recorded.plans as unknown as Readonly<Record<string, OpeningPlan>>;
const CAME = recorded.opened as unknown as Readonly<Record<string, Opened>>;
const NO = recorded.refused as Readonly<Record<string, { readonly sentence: string; readonly status: number }>>;
const no = (name: string) => refused(NO[name]!.sentence, NO[name]!.status);

const BILLING = CAN["usual"]!.project;
const WEBSITE = CAN["another"]!.project;
const ROOT = "/api/v1/conversation/new";
const at = (project: string) => `GET ${ROOT}?${new URLSearchParams({ project }).toString()}`;
const [NEW, PLAN, OPEN, SIGN, DECLINE] = [at(BILLING), `POST ${ROOT}/plan`, `POST ${ROOT}/open`, `POST ${ROOT}/sign`, `POST ${ROOT}/decline`];
const ofPlan = ({ turn }: OpeningPlan) => `GET ${ROOT}/opened?${new URLSearchParams({ turn: turn ?? "" }).toString()}`;

const FREE = PLANS["with_message"]!;
const LOCKED = PLANS["bigger_with_message"]!;
const [OPENED, SIGNED] = [ofPlan(FREE), ofPlan(LOCKED)];
const THERE = CAME["there"]!;
const FIRST = CAN["usual"]!.says;
const OWN = CAN["usual"]!.models[0]!.says;
const WORDS = "Why is the report slow?\n\nLook at the queries first.";
const UNSURE = "The Mac did not answer. Looking whether the conversation opened there.";

/** Somebody else's screen of a project: it draws the buttons and one sheet, and knows none of them. */
function Stage() {
  const query = useQuery();
  const here = useHere();
  if (query === null) return null;
  const { project = "", sheet } = query;
  return (
    <>
      <ProjectSheetButtons onOpen={(id) => here.push({ project, sheet: id })} />
      {sheet !== undefined && <OpenProjectSheet id={sheet} project={project} onClose={() => here.replace({ project })} />}
    </>
  );
}
const stage = definePlugin({ id: "a-stage", screens: [{ path: "project", title: "One project", tab: null, View: Stage }] });

interface Shown {
  readonly passkeys?: boolean;
  readonly project?: string;
}

/** The sheet tapped open over a Mac whose answers a test can change. */
async function shown(answers: Record<string, unknown> = {}, { passkeys = false, project = BILLING }: Shown = {}) {
  const mac: Record<string, unknown> = { [NEW]: answered(CAN["usual"]), [PLAN]: answered(FREE), ...answers };
  const host = { ...aHost(mac as never), installed: { screens: ["project", "conversation"], documentBlocks: [], projectSheets: sessions.projectSheets } };
  host.passkey.can = () => passkeys;
  host.passkey.assert.mockResolvedValue({ key_id: "aw", authenticator_data: "YQ", client_data_json: "Yg", signature: "cw" });
  const drawn = await showScreen(stage, "project", { host, query: { project } });
  await tap("New conversation");
  return { ...drawn, host, mac, pass: (milliseconds: number) => act(() => host.clock.pass(milliseconds)) };
}
type Sheet = Awaited<ReturnType<typeof shown>>;

const button = (name: string | RegExp) => screen.getByRole("button", { name });
const has = (name: string | RegExp) => screen.queryByRole("button", { name }) !== null;
const isDisabled = (name: string) => button(name).matches(":disabled");
const tap = async (name: string | RegExp) => {
  await act(async () => {
    fireEvent.click(button(name));
    await settled();
  });
};
const take = async (name: string | RegExp) => {
  fireEvent.click(screen.getByRole("radio", { name }));
  await act(settled);
};
const name = () => screen.getByRole<HTMLInputElement>("textbox", { name: "Name" });
const message = () => screen.getByRole<HTMLTextAreaElement>("textbox", { name: "First message, if you like" });
const type = (field: HTMLElement, value: string) => fireEvent.change(field, { target: { value } });
const text = () => screen.getByRole("dialog").textContent?.replace(/\s+/g, " ") ?? "";
const times = (words: string) => text().split(words.replace(/\s+/g, " ")).length - 1;
const heading = (title: string) => screen.getByRole("heading", { name: title });
const checked = () => within(screen.getByRole("list", { name: "What was looked at just now" })).getAllByRole("listitem").map((one) => one.textContent);
const sentTo = ({ host }: Sheet, path: string) => host.sent.filter(({ address }) => address === `${ROOT}/${path}`).map(({ body }) => body);
const plans = (sheet: Sheet) => sentTo(sheet, "plan") as Opening[];
const kept = () => sessionStorage.getItem("oracle.opening");

/** Typed, and looked at by the Mac. */
async function typed(answers: Record<string, unknown> = {}, more: Shown = {}) {
  const sheet = await shown(answers, more);
  type(name(), "Look at the slow report");
  type(message(), WORDS);
  await sheet.pass(600);
  return sheet;
}

const isAsTyped = () => {
  expect(name().value).toBe("Look at the slow report");
  expect(message().value).toBe(WORDS);
};

beforeEach(() => sessionStorage.clear());
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("the sheet", () => {
  it("is one this feature lends to a project's screen", () => {
    expect(sessions.projectSheets.map(({ id, words }) => [id, words])).toEqual([["conversation", "New conversation"]]);
  });
  it("is heard in the board's order, each once", async () => {
    const { container } = await shown();
    expect(heading("Open a new conversation?")).toBeTruthy();
    const said = [
      "New conversation", "Open a new conversation?", FIRST, "Billing", "Name", "First message, if you like", "Leave it empty to start without one",
      "Model", OWN, ...FREE.checked, "Exact command and folder", "Open the conversation", "Go back",
    ];
    let from = 0;
    for (const one of said) {
      const found = text().indexOf(one, from);
      expect(found, one).toBeGreaterThanOrEqual(from);
      from = found + one.length;
    }
    for (const one of [FIRST, OWN, ...FREE.checked]) expect(times(one)).toBe(1);
    expect(checked()).toEqual(FREE.checked);
    for (const { value } of FREE.technical) expect(text()).toContain(value);
    expect(container.querySelector("[style]")).toBeNull();
  });
  it("copies the exact command, which opens nothing", async () => {
    const write = vi.fn(() => Promise.resolve());
    vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText: write } });
    const sheet = await shown();
    const { value } = FREE.technical.find((one) => one.name === "Command")!;
    fireEvent.click(screen.getByText("Exact command and folder"));
    expect(times(value)).toBe(1);
    await tap("Copy: Command");
    expect(write.mock.calls).toEqual([[value]]);
    expect(text()).toContain("Copied.");
    expect(sentTo(sheet, "open")).toEqual([]);
  });
  it("can be opened with nothing typed, and is looked at once by itself", async () => {
    const sheet = await shown({ [PLAN]: answered(PLANS["nothing_typed"]), [OPEN]: answered(CAME["opening"]) });
    expect(plans(sheet)).toEqual([{ project: BILLING, name: null, words: null, model: null }]);
    expect(isDisabled("Open the conversation")).toBe(false);
    expect(kept()).toBeNull();
    await tap("Open the conversation");
    expect(sentTo(sheet, "open")).toEqual([{ turn: PLANS["nothing_typed"]!.turn }]);
  });
  it("is looked at 600 ms after the last letter, and what was looked at changes with the name", async () => {
    const sheet = await shown({ [PLAN]: answered(PLANS["nothing_typed"]) });
    expect(checked()).toEqual(PLANS["nothing_typed"]!.checked);
    sheet.mac[PLAN] = answered(FREE);
    type(name(), "Look");
    await sheet.pass(599);
    type(name(), "Look at the slow report");
    await sheet.pass(599);
    expect(plans(sheet)).toHaveLength(1);
    expect(isDisabled("One moment")).toBe(true);
    // What was so of the name before is not said of this one.
    expect(screen.queryByRole("list", { name: "What was looked at just now" })).toBeNull();
    await sheet.pass(1);
    expect(plans(sheet)[1]).toEqual({ project: BILLING, name: "Look at the slow report", words: null, model: null });
    expect(checked()).toEqual(FREE.checked);
    type(message(), " \n");
    await sheet.pass(600);
    expect(plans(sheet)[2]).toMatchObject({ words: null });
    type(message(), WORDS);
    await sheet.pass(600);
    expect(plans(sheet)[3]).toMatchObject({ name: "Look at the slow report", words: WORDS });
  });
  it.each(Object.entries(PLANS).filter(([, { turn }]) => turn !== null))("says a sentence for each thing that was looked at: %s", async (_name, plan) => {
    await typed({ [PLAN]: answered(plan) });
    expect(checked()).toEqual(plan.checked);
  });
  it.each(Object.entries(CAN).filter(([, { unread }]) => unread === null))("has the models of its project: %s", async (_name, said) => {
    await shown({ [NEW]: answered(said) });
    expect(button(/^Model/).textContent).toContain(said.models[0]!.says);
    await tap(/^Model/);
    expect(screen.getByRole("group", { name: said.model_says })).toBeTruthy();
    expect(screen.getAllByRole("radio")).toHaveLength(said.models.length);
  });
  it("closes with Go back, and declines nothing", async () => {
    const sheet = await typed();
    await tap("Go back");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(sentTo(sheet, "decline")).toEqual([]);
  });
  it("says that it reads, and keeps trying where the Mac does not answer", async () => {
    let answer = (_: unknown) => undefined as void;
    const sheet = await shown({ [NEW]: new Promise((later) => (answer = later)) });
    expect(text()).toContain("Reading it.");
    expect(screen.queryByRole("textbox")).toBeNull();
    await act(async () => (answer(UNREACHED), await settled()));
    expect(text()).toContain("The Mac did not answer. Trying again.");
    sheet.mac[NEW] = answered(CAN["usual"]);
    await sheet.pass(10_000);
    expect(text()).toContain(FIRST);
    sheet.mac[NEW] = UNREACHED;
    await sheet.pass(5000);
    expect(text()).toContain(FIRST);
    expect(text()).toContain("The Mac did not answer. Trying again.");
  });
});

describe("where none can be opened", () => {
  it.each(Object.entries(CAN).filter(([, { unread }]) => unread !== null))("says why, with the project alone: %s", async (_name, said) => {
    const sheet = await shown({ [NEW]: answered(said) });
    expect(times(said.says)).toBe(1);
    expect(within(screen.getByRole("dialog")).getByText("Billing")).toBeTruthy();
    expect(screen.queryByRole("textbox")).toBeNull();
    expect(within(screen.getByRole("dialog")).getAllByRole("button").map((one) => one.textContent)).toEqual([""]);
    expect(plans(sheet)).toEqual([]);
    // It is asked again by itself.
    sheet.mac[NEW] = answered(CAN["usual"]);
    await sheet.pass(5000);
    expect(plans(sheet)).toHaveLength(1);
    expect(isDisabled("Open the conversation")).toBe(false);
  });
  it("keeps what is typed meanwhile", async () => {
    const sheet = await typed();
    sheet.mac[NEW] = answered(CAN["unread"]);
    await sheet.pass(5000);
    expect(screen.queryByRole("textbox")).toBeNull();
    sheet.mac[NEW] = answered(CAN["usual"]);
    await sheet.pass(5000);
    isAsTyped();
  });
  it("says that the project is gone, first or later, and nothing else", async () => {
    const GONE = NO["project_gone"]!.sentence;
    const { unmount } = await shown({ [NEW]: no("project_gone") });
    expect(text()).toBe(`New conversationOpen a new conversation?${GONE}`);
    unmount();
    const later = await typed();
    later.mac[NEW] = no("project_gone");
    await later.pass(5000);
    expect(text()).toBe(`New conversationOpen a new conversation?${GONE}`);
  });
});

describe("the model", () => {
  it("is picked in the sheet's place, with nothing lost and the keyboard on its row", async () => {
    const sheet = await typed();
    await tap(/^Model/);
    expect(heading("Which model?")).toBeTruthy();
    expect(screen.getByRole("group", { name: CAN["usual"]!.model_says })).toBeTruthy();
    expect(screen.queryByRole("textbox")).toBeNull();
    expect(screen.getAllByRole("radio")).toHaveLength(CAN["usual"]!.models.length);
    expect(screen.getByRole<HTMLInputElement>("radio", { name: OWN }).checked).toBe(true);
    await take(/^Sonnet/);
    await tap("Go back");
    expect(document.activeElement).toBe(button(/^Model/));
    expect(button(/^Model/).textContent).toContain(OWN);
    isAsTyped();
    expect(plans(sheet)).toHaveLength(2);
    await tap(/^Model/);
    await take(/^Sonnet/);
    await tap("Take it");
    expect(document.activeElement).toBe(button(/^Model/));
    expect(button(/^Model/).textContent).toContain("Sonnet");
    isAsTyped();
    // A pick is asked about at once, with no letter to wait for.
    expect(plans(sheet)).toHaveLength(3);
    expect(plans(sheet)[2]).toMatchObject({ name: "Look at the slow report", words: WORDS, model: "sonnet" });
    await tap(/^Model/);
    await take(OWN);
    await tap("Take it");
    expect(plans(sheet)[3]).toMatchObject({ model: null });
  });
  it("has what each means under it, and the lock on what asks for the passkey", async () => {
    await shown();
    await tap(/^Model/);
    for (const { says, more, locked } of CAN["usual"]!.models) {
      const ring = screen.getByRole("radio", { name: new RegExp(`^${says}`) });
      expect(document.getElementById(ring.getAttribute("aria-describedby") ?? "")?.textContent ?? null).toBe(more);
      expect(ring.closest("label")?.textContent?.includes("Asks for your passkey.")).toBe(locked);
    }
    expect(text()).not.toContain("This one asks for your passkey");
    await take(/^Fable/);
    expect(text()).toContain("This one asks for your passkey when you open the conversation.");
    const described = button("Take it").getAttribute("aria-describedby") ?? "";
    expect(document.getElementById(described)?.textContent).toContain("This one asks for your passkey");
  });
  it("still names what was picked where it cannot be picked any more", async () => {
    const sheet = await typed();
    await tap(/^Model/);
    await take(/^Sonnet/);
    await tap("Take it");
    sheet.mac[NEW] = answered({ ...CAN["usual"]!, models: CAN["usual"]!.models.slice(0, 1) });
    sheet.mac[PLAN] = answered(PLANS["choice_gone"]);
    await sheet.pass(5000);
    type(name(), "Another");
    await sheet.pass(600);
    expect(button(/^Model/).textContent).toContain("Sonnet");
    expect(times(PLANS["choice_gone"]!.refused!)).toBe(1);
    await tap(/^Model/);
    expect(isDisabled("Take it")).toBe(true);
  });
});

describe("why it cannot be opened", () => {
  it.each([
    ["private_words", message, "Write to somebody@example.com."],
    ["private_name", name, "For somebody@example.com"],
  ] as const)("marks what is private in its field, and keeps none of it in this tab: %s", async (which, field, words) => {
    const PRIVATE = PLANS[which]!;
    const mark = PRIVATE.marks[0]!;
    const sheet = await typed();
    expect(kept()).toContain("Look at the slow report");
    sheet.mac[PLAN] = answered(PRIVATE);
    const bad = words.replace("somebody@example.com", mark);
    type(field(), bad);
    expect(kept()).not.toContain(mark);
    await sheet.pass(600);
    expect(times(PRIVATE.refused!)).toBe(1);
    expect(document.querySelector("mark")?.textContent).toBe(mark);
    expect(field().value).toBe(bad);
    expect(kept()).not.toContain(mark);
    expect(isDisabled("Open the conversation")).toBe(true);
    // The mark stays while the next words are looked at.
    type(field(), `And ${bad}`);
    expect(document.querySelector("mark")).toBeTruthy();
    sheet.mac[PLAN] = answered(FREE);
    type(field(), "Look.");
    await sheet.pass(600);
    expect(text()).not.toContain(PRIVATE.refused!);
    expect(document.querySelector("mark")).toBeNull();
    expect(kept()).toContain("Look.");
  });
  it("forgets what it kept of any project once something in it is found private", async () => {
    const other = { [WEBSITE]: { run: null, wanted: { name: "", words: "The queries again", model: null } } };
    sessionStorage.setItem("oracle.opening", JSON.stringify({ ...other, "/work/third": { run: null, wanted: { name: "Third", words: "", model: null } } }));
    const sheet = await typed();
    sheet.mac[PLAN] = answered({ ...PLANS["private_words"]!, marks: ["queries"] });
    type(message(), `${WORDS} Today.`);
    await sheet.pass(600);
    expect(kept()).not.toContain("queries");
    expect(kept()).toContain("Third");
  });
  it("keeps all of a long paste, says that it is too long, and sends none of it", async () => {
    const LONG = PLANS["too_long"]!.refused!;
    const sheet = await typed();
    const pasted = "a".repeat(4012);
    expect(message().hasAttribute("maxlength")).toBe(false);
    type(message(), pasted);
    expect(message().value).toBe(pasted);
    expect(text()).toContain("12 letters too many");
    // At once, and in the Mac's own words: there is no answer to wait for.
    expect(times(LONG)).toBe(1);
    expect(isDisabled("Open the conversation")).toBe(true);
    const asked = plans(sheet).length;
    await sheet.pass(10_000);
    await tap(/^Model/);
    await take(/^Sonnet/);
    await tap("Take it");
    expect(plans(sheet)).toHaveLength(asked);
    expect(kept()).not.toContain("aaaa");
    type(message(), "ä€".repeat(2000));
    expect(text()).not.toContain(LONG);
    await sheet.pass(600);
    // More bytes than a route usually takes.
    expect(plans(sheet)).toHaveLength(asked + 1);
    expect(name().maxLength).toBe(60);
  });
  it.each(Object.entries(PLANS).filter(([, { refused: why, marks }]) => why !== null && marks.length === 0))("says it once and keeps the fields: %s", async (_name, plan) => {
    await typed({ [PLAN]: answered(plan) });
    expect(times(plan.refused!)).toBe(1);
    expect(isDisabled("Open the conversation")).toBe(true);
    isAsTyped();
    expect(kept()).toContain("Look at the slow report");
  });
  it.each(["plan_unread", "plan_works_unread", "plan_project_gone", "plan_another_program"])("looks anew where the Mac cannot say it now: %s", async (why) => {
    const sheet = await typed({ [PLAN]: no(why) });
    expect(times(NO[why]!.sentence)).toBe(1);
    isAsTyped();
    expect(kept()).toBeNull();
    sheet.mac[PLAN] = answered(FREE);
    await sheet.pass(5000);
    expect(isDisabled("Open the conversation")).toBe(false);
  });
  it("asks again by itself where the Mac does not answer, with all that is typed", async () => {
    const sheet = await typed({ [PLAN]: UNREACHED });
    expect(times("The Mac did not answer. Trying again.")).toBe(1);
    isAsTyped();
    expect(isDisabled("One moment")).toBe(true);
    sheet.mac[PLAN] = answered(FREE);
    await sheet.pass(5000);
    expect(isDisabled("Open the conversation")).toBe(false);
  });
});

describe("the passkey", () => {
  const ASKS = { [PLAN]: answered(LOCKED), [OPEN]: answered(CAME["asks"]), [SIGNED]: answered(CAME["asks"]) };

  it("says why at the lock, and shows all that is signed on a step of its own", async () => {
    const sheet = await typed({ ...ASKS, [SIGN]: answered(THERE) }, { passkeys: true });
    expect(times(LOCKED.says!)).toBe(1);
    const described = button("Open the conversation").getAttribute("aria-describedby") ?? "";
    expect(document.getElementById(described)?.textContent).toBe(LOCKED.says);
    await tap("Open the conversation");
    expect(heading("Your signature")).toBeTruthy();
    for (const said of [LOCKED.where, LOCKED.was, LOCKED.becomes!, "It begins with your message:"]) expect(text()).toContain(said);
    expect(times(`It is for this conversation alone: “${LOCKED.name}”. Without it, the conversation does not open.`)).toBe(1);
    // All of it, as it was typed.
    expect(screen.getByText((_, one) => one?.textContent === WORDS && one.children.length === 0)).toBeTruthy();
    await tap("Use my passkey");
    await act(settled);
    expect(sheet.host.passkey.assert).toHaveBeenCalledWith(CAME["asks"]!.change.ask);
    expect(sentTo(sheet, "sign")[0]).toMatchObject({ request: CAME["asks"]!.change.ask?.request, key_id: "aw" });
    expect(heading("It is open")).toBeTruthy();
  });
  it("says nothing of a message where there is none", async () => {
    await shown(ASKS, { passkeys: true });
    await tap("Open the conversation");
    expect(text()).toContain("It is for this conversation alone");
    expect(text()).not.toContain("It begins with your message");
  });
  it("waits while the Mac gets it ready, and has no way back once it is signed", async () => {
    const sheet = await typed({ ...ASKS, [OPEN]: answered(CAME["preparing"]), [SIGNED]: answered(CAME["preparing"]) }, { passkeys: true });
    await tap("Open the conversation");
    expect(text()).toContain("Getting it ready to sign.");
    expect(isDisabled("One moment")).toBe(true);
    sheet.mac[SIGNED] = answered(CAME["asks"]);
    await sheet.pass(1000);
    sheet.mac[SIGN] = answered(CAME["opening"]);
    await tap("Use my passkey");
    await act(settled);
    expect(text()).toContain("Opening it on the Mac.");
    expect(has("Go back")).toBe(false);
    expect(isDisabled("One moment")).toBe(true);
    sheet.mac[SIGNED] = answered(THERE);
    await sheet.pass(1000);
    expect(text()).toContain(THERE.change.says);
  });
  it("that did not fit can be given again", async () => {
    await typed({ ...ASKS, [SIGN]: no("misfit") }, { passkeys: true });
    await tap("Open the conversation");
    await tap("Use my passkey");
    await act(settled);
    expect(times(NO["misfit"]!.sentence)).toBe(1);
    expect(isDisabled("Use my passkey")).toBe(false);
  });
  it("nobody answered is looked for, and has no way back once the Mac has it", async () => {
    const sheet = await typed({ ...ASKS, [SIGN]: UNREACHED }, { passkeys: true });
    await tap("Open the conversation");
    await tap("Use my passkey");
    await act(settled);
    expect(times(UNSURE)).toBe(1);
    sheet.mac[SIGNED] = answered(CAME["opening"]);
    await sheet.pass(1000);
    expect(text()).toContain("Opening it on the Mac.");
    expect(has("Go back")).toBe(false);
  });
  it("gone back from says so, with all that was typed", async () => {
    const sheet = await typed({ ...ASKS, [DECLINE]: answered(CAME["went_back"]) }, { passkeys: true });
    await tap("Open the conversation");
    await tap("Go back");
    expect(sentTo(sheet, "decline")).toEqual([{ turn: LOCKED.turn }]);
    expect(times(CAME["went_back"]!.change.says)).toBe(1);
    isAsTyped();
    expect(isDisabled("Open the conversation")).toBe(false);
    type(name(), "Another");
    expect(text()).not.toContain(CAME["went_back"]!.change.says);
  });
  it("nobody gave in time says so, on the sheet as it was", async () => {
    const sheet = await typed(ASKS, { passkeys: true });
    await tap("Open the conversation");
    sheet.mac[SIGNED] = answered(CAME["too_late"]);
    await sheet.pass(1000);
    expect(times(CAME["too_late"]!.change.says)).toBe(1);
    isAsTyped();
  });
  it("is declined where the sheet is closed over it, and what was typed stays", async () => {
    const sheet = await typed(ASKS, { passkeys: true });
    await tap("Open the conversation");
    await tap("Close");
    expect(sentTo(sheet, "decline")).toHaveLength(1);
    await tap("New conversation");
    isAsTyped();
  });
  it.each([
    [true, PLANS["no_passkey"]!, PLANS["no_passkey"]!.signing!.why_not!],
    [true, PLANS["not_secure"]!, PLANS["not_secure"]!.signing!.why_not!],
    [false, LOCKED, "This browser cannot ask for a passkey."],
  ])("that cannot be asked for here has the line for the Mac in the button's place", async (passkeys, plan, why) => {
    const write = vi.fn(() => Promise.resolve());
    vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText: write } });
    await typed({ [PLAN]: answered(plan) }, { passkeys });
    expect(times(plan.says!)).toBe(1);
    expect(text()).toContain(`${why}Run this line at the Mac:`);
    expect(has("Open the conversation") || has("One moment")).toBe(false);
    await tap("Copy");
    expect(write).toHaveBeenCalledWith(plan.signing?.line);
    expect(has("Go back")).toBe(true);
  });
});

describe("the yes", () => {
  it("is sent once, however often it is tapped, and nothing else is heard meanwhile", async () => {
    const sheet = await typed({ [OPEN]: answered(CAME["opening"]), [OPENED]: answered(CAME["opening"]) });
    await act(async () => {
      const main = button("Open the conversation");
      fireEvent.click(main);
      fireEvent.click(main);
      await settled();
    });
    expect(sentTo(sheet, "open")).toEqual([{ turn: FREE.turn }]);
    expect(times("Opening it on the Mac.")).toBe(1);
    expect(isDisabled("One moment")).toBe(true);
    type(name(), "Something else");
    type(message(), "Something else");
    isAsTyped();
    expect(button(/^Model/).matches(":disabled")).toBe(true);
    sheet.mac[OPENED] = answered(THERE);
    await sheet.pass(1000);
    expect(heading("It is open")).toBeTruthy();
    expect(kept()).toBeNull();
  });
  it.each(["busy", "name_taken", "moved", "no_passkey", "never_begun"])("refused says why, looks anew and can be given again: %s", async (why) => {
    const sheet = await typed({ [OPEN]: no(why) });
    const asked = plans(sheet).length;
    await tap("Open the conversation");
    expect(times(NO[why]!.sentence)).toBe(1);
    isAsTyped();
    expect(plans(sheet)).toHaveLength(asked + 1);
    expect(isDisabled("Open the conversation")).toBe(false);
  });
  it.each(["not_opened", "open_all_the_same", "taken_meanwhile"])("that came to nothing says why once, with all that was typed: %s", async (how) => {
    await typed({ [OPEN]: answered(CAME[how]) });
    await tap("Open the conversation");
    expect(times(CAME[how]!.change.says)).toBe(1);
    isAsTyped();
  });
  it("nobody answered is looked for, and never sent again", async () => {
    const sheet = await typed({ [OPEN]: UNREACHED });
    await tap("Open the conversation");
    expect(times(UNSURE)).toBe(1);
    sheet.mac[OPENED] = answered(THERE);
    await sheet.pass(5000);
    expect(text()).toContain(THERE.change.says);
    expect(sentTo(sheet, "open")).toHaveLength(1);
  });
  it("the Mac has forgotten since says so in the Mac's words, on the sheet as it was", async () => {
    const sheet = await typed({ [OPEN]: answered(CAME["opening"]), [OPENED]: answered(CAME["opening"]) });
    await tap("Open the conversation");
    sheet.mac[OPENED] = no("not_known");
    await sheet.pass(1000);
    expect(times(NO["not_known"]!.sentence)).toBe(1);
    expect(text()).not.toContain("knows of no new conversation");
    isAsTyped();
    type(name(), "Another");
    expect(text()).not.toContain(NO["not_known"]!.sentence);
  });
  it("that never arrived asks to look under the leftovers first", async () => {
    await typed({ [OPEN]: UNREACHED, [OPENED]: no("not_known") });
    await tap("Open the conversation");
    expect(times("The Mac did not answer and knows of no new conversation. Look under “Leftovers” before you open another one.")).toBe(1);
    expect(text()).not.toContain(NO["not_known"]!.sentence);
    isAsTyped();
  });
});

describe("after it", () => {
  const over = async (first: Opened) => {
    const sheet = await typed({ [OPEN]: answered(first), [OPENED]: answered(first) });
    await tap("Open the conversation");
    return sheet;
  };
  const buttons = () => within(screen.getByRole("dialog")).getAllByRole("button").map((one) => one.textContent);

  it("waits until it is there, and then opens it in this sheet's place", async () => {
    const sheet = await over(CAME["looked_for"]!);
    expect(heading("It is opening")).toBeTruthy();
    for (const said of ["Billing", CAME["looked_for"]!.change.says, CAME["looked_for"]!.change.holds!]) expect(text()).toContain(said);
    expect(buttons()).toEqual(["", "One moment", "Done"]);
    expect(isDisabled("One moment")).toBe(true);
    sheet.mac[OPENED] = answered(THERE);
    await sheet.pass(5000);
    expect(heading("It is open")).toBeTruthy();
    expect(times(THERE.change.says)).toBe(1);
    expect(buttons()).toEqual(["", "Open the conversation", "Done"]);
    // It begins a task, and goes by another key from then on.
    sheet.mac[OPENED] = answered({ ...THERE, conversation: `${BILLING}|abc` });
    await sheet.pass(5000);
    await tap("Open the conversation");
    expect(sheet.host.navigation.instead).toHaveBeenCalledWith("conversation", { of: `${BILLING}|abc` });
  });
  it("says that it is not to be seen, looks for it all the while, and says when it was closed since", async () => {
    const sheet = await over(CAME["not_to_be_seen"]!);
    expect(heading("It is not to be seen")).toBeTruthy();
    expect(text()).toContain(CAME["not_to_be_seen"]!.change.says);
    expect(buttons()).toEqual(["", "Done"]);
    sheet.mac[OPENED] = answered(THERE);
    await sheet.pass(5000);
    expect(has("Open the conversation")).toBe(true);
    sheet.mac[OPENED] = answered(CAME["not_to_be_seen"]);
    await sheet.pass(5000);
    expect(heading("It is not to be seen")).toBeTruthy();
    await tap("Done");
    expect(screen.queryByRole("dialog")).toBeNull();
    await tap("New conversation");
    expect(name().value).toBe("");
    expect(message().value).toBe("");
  });
  it("does not wait for ever for one the Mac knows nothing of any more", async () => {
    const sheet = await over(CAME["looked_for"]!);
    sheet.mac[OPENED] = UNREACHED;
    await sheet.pass(5000);
    expect(heading("It is opening")).toBeTruthy();
    expect(times("The Mac did not answer. Trying again.")).toBe(1);
    sheet.mac[OPENED] = no("not_known");
    await sheet.pass(10_000);
    expect(heading("It is not to be seen")).toBeTruthy();
    expect(times(NO["not_known"]!.sentence)).toBe(1);
    expect(text()).not.toContain(CAME["looked_for"]!.change.says);
    expect(buttons()).toEqual(["", "Done"]);
  });
  it("keeps what was said of one that is there where the Mac says no more", async () => {
    const sheet = await over(THERE);
    sheet.mac[OPENED] = no("not_known");
    await sheet.pass(5000);
    expect(text()).toContain(THERE.change.says);
    expect(has("Open the conversation")).toBe(true);
  });
});

describe("what is typed", () => {
  it("is there when the sheet is opened again, each project's for itself", async () => {
    const other = { [WEBSITE]: { run: null, wanted: { name: "Another", words: "", model: null } } };
    sessionStorage.setItem("oracle.opening", JSON.stringify(other));
    const sheet = await shown({ [at(WEBSITE)]: answered(CAN["another"]) });
    expect(name().value).toBe("");
    type(name(), "Look at the slow report");
    type(message(), WORDS);
    await sheet.pass(600);
    await tap(/^Model/);
    await take(/^Sonnet/);
    await tap("Take it");
    await tap("Close");
    await tap("New conversation");
    isAsTyped();
    expect(button(/^Model/).textContent).toContain("Sonnet");
    sheet.unmount();
    await shown({ [at(WEBSITE)]: answered(CAN["another"]) }, { project: WEBSITE });
    expect(name().value).toBe("Another");
  });
  it("that was not looked at yet is not kept", async () => {
    await shown();
    type(message(), WORDS);
    expect(kept()).toBeNull();
    await tap("Close");
    await tap("New conversation");
    expect(message().value).toBe("");
  });
  it("is followed with its change after a closed sheet, and gone once it is open", async () => {
    const sheet = await typed({ [OPEN]: answered(CAME["opening"]), [OPENED]: answered(CAME["opening"]) });
    await tap("Open the conversation");
    await tap("Close");
    expect(sentTo(sheet, "decline")).toEqual([]);
    sheet.mac[OPENED] = answered(THERE);
    await tap("New conversation");
    await act(settled);
    expect(text()).toContain(THERE.change.says);
    expect(sentTo(sheet, "open")).toHaveLength(1);
    await tap("Done");
    await tap("New conversation");
    expect(name().value).toBe("");
  });
  it("is gone with the last letter, and what is no kept text is left alone", async () => {
    sessionStorage.setItem("oracle.opening", "{");
    const sheet = await shown();
    expect(name().value).toBe("");
    type(name(), "Look");
    await sheet.pass(600);
    expect(kept()).toContain("Look");
    type(name(), "");
    expect(kept()).toBeNull();
    sheet.unmount();
    sessionStorage.setItem("oracle.opening", JSON.stringify({ [BILLING]: { wanted: { name: 1 } }, [WEBSITE]: null }));
    await shown();
    expect(name().value).toBe("");
  });
});

describe("the sheet that was open before", () => {
  it("stands there at once and looks at what is typed at once, before the Mac says anew what can be opened", async () => {
    const sheet = await shown();
    await act(() => window.history.back());
    await act(settled);
    act(() => sheet.host.here.replace({ project: BILLING }));
    expect(screen.queryByRole("dialog")).toBeNull();
    sheet.mac[NEW] = new Promise(() => undefined);
    const before = plans(sheet).length;
    fireEvent.click(button("New conversation"));
    expect(text()).toContain(FIRST);
    await act(settled);
    expect(plans(sheet).length).toBeGreaterThan(before);
    expect(isDisabled("Open the conversation")).toBe(false);
  });
  it("is empty of what the Mac refuses to say again", async () => {
    const sheet = await shown();
    act(() => sheet.host.here.replace({ project: BILLING }));
    sheet.mac[NEW] = refused("Billing is not registered on this Mac any more.", 404);
    await tap("New conversation");
    expect(text()).not.toContain(FIRST);
  });
});
