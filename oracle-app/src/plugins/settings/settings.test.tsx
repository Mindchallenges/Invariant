import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import settings from ".";
import type { Setting } from "./entities/contract";
import { CHANGES, LISTS, PLANS, SETTINGS, aMacWith, answered, failed, refused, settled } from "./tests/a-mac";

const BILLING = LISTS.billing.project ?? "";
const WEBSITE = LISTS.website.projects[1]?.key ?? "";

/** The screen at an address, over a Mac moved by hand. */
async function show(setting: Setting = SETTINGS.cap, opened = false) {
  const base = aHost();
  const at = aMacWith(base, setting);
  const { reader, sender, passkey } = at;
  const query: Record<string, string> = opened ? { project: BILLING, key: setting.key } : {};
  return { at, ...(await showScreen(settings, "settings", { query, host: { ...base, reader, sender, passkey } })) };
}

const tap = async (name: string | RegExp, role = "button") => {
  await act(async () => {
    fireEvent.click(screen.getByRole(role, { name }));
    await settled();
  });
};
const sheet = () => within(screen.getByRole("dialog"));

beforeEach(() => sessionStorage.clear());

describe("the list", () => {
  it("begins with what is asked, the projects and what a lock means", async () => {
    await show();
    expect(settings.tabs.map((tab) => tab.title)).toEqual(["Settings"]);
    expect(screen.getByText("No calls for you here, and nothing changes by itself.")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Billing" }).getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByText(/^A lock means: making it safer is free/)).toBeTruthy();
    expect(screen.getAllByRole("heading", { level: 2 }).map((one) => one.textContent)).toEqual([
      "Line",
      "Checkpoints",
      "Models and agents",
      "House rules",
      "Project",
      "Storage",
      "Trusted devices and passkeys",
      "Questions to you",
    ]);
  });
  it("has in a row its name, its value, its lock, and what the others have", async () => {
    await show();
    const row = screen.getByRole("button", { name: /^Tasks started a day/ });
    expect(row.textContent).toBe("Tasks started a dayThe other project: No limit6Asks for your passkey when it gets looser.");
    expect(screen.getByRole("button", { name: /^Week’s budget/ }).textContent).toContain("On this Mac");
    expect(screen.getByRole("button", { name: /^Tell me when nothing moves for/ }).textContent).not.toContain("passkey");
  });
  it("has the limits of the free space, all of the Mac, two of them locked", async () => {
    await show();
    const storage = within(screen.getByRole("region", { name: "Storage" }));
    const lock = "Asks for your passkey when it gets looser.";
    expect(storage.getAllByRole("button").map((row) => row.textContent)).toEqual([
      "Tell me when less is free thanOn this Mac100 GB, the usual limit",
      `New tasks need this much spaceOn this Mac50 GB, the usual limit${lock}`,
      `Test runs need this much spaceOn this Mac20 GB, the usual limit${lock}`,
      "Tell a task to tidy up aboveOn this Mac10 GB, the usual limit",
    ]);
  });
  it("keeps the rest of a group behind one row, opened in place", async () => {
    await show();
    const line = screen.getByRole("region", { name: "Line" });
    // Counted in the recording: a setting the Mac gains is one more there.
    const { rows = [] } = LISTS.billing.groups.find(({ title }) => title === "Line") ?? {};
    const behind = rows.filter((row) => !row.first).length;
    expect(behind).toBeGreaterThan(0);
    expect(within(line).getAllByRole("listitem")).toHaveLength(9);
    await act(async () => fireEvent.click(within(line).getByRole("button", { name: `${behind} more` })));
    expect(within(line).getAllByRole("listitem")).toHaveLength(9 + behind);
    await act(async () => fireEvent.click(within(line).getByRole("button", { name: "Show fewer" })));
    expect(within(line).getAllByRole("listitem")).toHaveLength(9);
  });
  it("leads to another feature's screen where the app has it, and opens the row's sheet where not", async () => {
    const { groups } = LISTS.billing;
    const opens = { kind: "screen" as const, to: "signers", query: {} };
    const leading = { ...LISTS.billing, groups: groups.map((group) => ({ ...group, rows: group.rows.map((row) => (row.key === "door.signers" ? { ...row, opens } : row)) })) };
    const { at, unmount } = await show();
    at.mac.list = answered(leading);
    await act(() => at.clock.pass(5000));
    expect(screen.getByRole("button", { name: /^Passkeys that can sign/ })).toBeTruthy();
    unmount();
    const base = aHost();
    const other = aMacWith(base, SETTINGS.cap);
    other.mac.list = answered(leading);
    const installed = { screens: ["settings", "signers"], documentBlocks: [], projectSheets: [] };
    await showScreen(settings, "settings", { host: { ...base, installed, reader: other.reader } });
    expect(screen.getByRole("link", { name: /^Passkeys that can sign/ }).getAttribute("href")).toBe("/signers");
  });
  it("says of what is done at the Mac what it is, and has its lines to copy", async () => {
    await show(SETTINGS.pass);
    await tap(/^Allow a pass/);
    expect(new URLSearchParams(window.location.search).get("key")).toBe("door.pass");
    expect(sheet().getByText(/^One file that a house rule does not hold for/)).toBeTruthy();
    expect(sheet().getByText(/^It is done at the Mac, in the folder of Billing\./)).toBeTruthy();
    expect(sheet().queryByText(/^Now:/)).toBeNull();
    const line = sheet().getByText((_, one) => one?.tagName === "CODE" && one.textContent.startsWith("invariant guidelines except "));
    const writeText = vi.fn(async (_: string) => undefined);
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    await tap("Copy: Give a file a pass");
    expect(writeText).toHaveBeenCalledWith(line.textContent);
    expect(sheet().getByRole("status").textContent).toBe("Copied.");
    // A page without HTTPS has no clipboard: the line is marked, to be copied by hand.
    vi.stubGlobal("navigator", {});
    await tap("Copy: Give a file a pass");
    expect(window.getSelection()?.toString()).toBe(line.textContent);
    expect(sheet().getByRole("status").textContent).toBe("The line is marked. Copy it from there.");
    vi.unstubAllGlobals();
  });
  it("says how many there are of what is done at the Mac, where that is known", async () => {
    await show(SETTINGS.devices, true);
    expect(sheet().getByText(/^Now:/).textContent).toBe("Now: 2");
    expect(sheet().getAllByRole("button", { name: /^Copy: / })).toHaveLength(3);
  });
  it("shows another project's after a tap, and never the old values under its name", async () => {
    const { at } = await show();
    const slow = { answer: (_: unknown) => {} };
    at.reader.read = () => new Promise((done) => (slow.answer = done as never));
    await tap("Website");
    expect(screen.queryByRole("region", { name: "Line" })).toBeNull();
    await act(async () => {
      slow.answer(answered(LISTS.website));
      await settled();
    });
    expect(screen.getByRole("button", { name: "Website" }).getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByRole("button", { name: /^Test command/ }).textContent).toContain("npm test");
    expect(new URLSearchParams(window.location.search).get("project")).toBe(WEBSITE);
  });
  it("says why a project, or all of it, cannot be read", async () => {
    const { at } = await show();
    const [billing, website] = LISTS.billing.projects;
    at.mac.list = answered({
      ...LISTS.billing,
      projects: [{ ...billing!, unread: "Its settings file has a mistake in line 4." }, website!],
      unread: "Its settings file has a mistake in line 4.",
      groups: [],
    });
    await act(() => at.clock.pass(5000));
    expect(screen.getByRole("button", { name: "Billing, cannot be read" })).toBeTruthy();
    expect(screen.getByText("Its settings file has a mistake in line 4.")).toBeTruthy();
  });
  it("says that the Mac did not answer while there is nothing to show", async () => {
    await showScreen(settings, "settings");
    expect(screen.getByRole("status").textContent).toBe("The Mac did not answer. Trying again.");
  });
});

describe("a free change", () => {
  it("is opened by its row, picked, saved and closed, and Back closes it too", async () => {
    const { at } = await show(SETTINGS.line);
    at.mac.plan = () => answered(PLANS["line-off"]);
    at.mac.apply = () => answered({ ...CHANGES.saved, says: "Changed to Off." });
    await tap(/^Start the next task by itself/);
    expect(new URLSearchParams(window.location.search).get("key")).toBe("oracle.chain.queue");
    expect(sheet().getByRole("group", { name: "When a task is done, the next one on the line starts without you." })).toBeTruthy();
    const rings = sheet().getAllByRole("radio");
    expect(rings.map((ring) => ring.closest("label")?.textContent)).toEqual(["Off", "Asks you first", "By itselfnow"]);
    expect(sheet().queryByRole("button", { name: "Save" })).toBeNull();
    await tap("Off", "radio");
    await tap("Save");
    expect(sheet().getByText("Changed to Off.")).toBeTruthy();
    expect(sheet().getByText("In Billing, from the next task on.")).toBeTruthy();
    await act(async () => {
      fireEvent.click(sheet().getByRole("button", { name: "Done" }));
      await new Promise((done) => setTimeout(done, 50));
    });
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });
  it("looks again when somebody is back at the page", async () => {
    const { at, host } = await show(SETTINGS.line, true);
    const before = at.looks.length;
    await act(async () => (host.returned(), await settled()));
    expect(at.looks.slice(before).map((look) => look.split("?")[0])).toEqual(["/settings", "/setting"]);
  });
  it("is saved by Return in its field, once it is known to be free", async () => {
    const { at } = await show(SETTINGS.cap, true);
    at.mac.plan = () => answered(PLANS["cap-4"]);
    at.mac.apply = () => answered(CHANGES.working);
    const field = sheet().getByRole("textbox", { name: "New value" });
    const form = field.closest("form")!;
    fireEvent.change(field, { target: { value: "4" } });
    fireEvent.submit(form);
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "One moment" }).disabled).toBe(true);
    await act(() => at.clock.pass(600));
    expect(sheet().getByText("It becomes: 4")).toBeTruthy();
    await act(async () => {
      fireEvent.submit(form);
      fireEvent.submit(form);
      await settled();
    });
    expect(at.sent.filter((one) => one.to === "apply")).toHaveLength(1);
    expect(at.busy.held()).toBe(true);
  });
  it("in every project names the one that is left out, before and after", async () => {
    const { at } = await show(SETTINGS.cap, true);
    at.mac.plan = () => answered(PLANS["cap-4-busy"]);
    at.mac.apply = () => answered(CHANGES["not-everywhere"]);
    await tap("Change it in both projects", "checkbox");
    expect(sheet().getByText("Website is left out. Its settings file has changes nobody has kept yet.")).toBeTruthy();
    await tap("Save");
    expect(sheet().getByText("Not changed in Website. Its settings file has changes nobody has kept yet.")).toBeTruthy();
  });
});

describe("a looser change", () => {
  it("says why it asks and what can go wrong, by the button itself", async () => {
    const { at } = await show(SETTINGS.route, true);
    at.mac.plan = () => answered(PLANS["route-none"]);
    expect(sheet().getByRole("radio", { name: /^No steps at all/ }).closest("label")?.textContent).toContain("Asks for your passkey.");
    await tap(/^No steps at all/, "radio");
    const button = sheet().getByRole("button", { name: "Sign and save" });
    const said = (button.getAttribute("aria-describedby") ?? "").split(" ").map((id) => document.getElementById(id)?.textContent);
    expect(said).toEqual([
      "Be careful. Nothing checks the work before it lands.",
      "This makes it looser, so it needs your passkey.",
    ]);
  });
  it("shows both values and the warning again, waits for the Mac, and is signed in the tap", async () => {
    const { at } = await show(SETTINGS.route, true);
    at.mac.plan = () => answered(PLANS["route-none"]);
    at.mac.apply = () => answered(CHANGES.preparing);
    at.mac.change = () => answered(CHANGES.asks);
    at.mac.sign = () => answered(CHANGES.signed);
    await tap(/^No steps at all/, "radio");
    await tap("Sign and save");
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "One moment" }).disabled).toBe(true);
    expect(document.activeElement?.textContent).toContain("Your signature is kept with the change.");
    await act(() => at.clock.pass(1000));
    const step = document.activeElement?.textContent ?? "";
    expect(step).toContain("In BillingBefore: A new featureAfter: No steps at all");
    expect(step).toContain("Be careful. Nothing checks the work before it lands.");
    await tap("Use my passkey");
    expect(sheet().getByText("Changed to No steps at all.")).toBeTruthy();
  });
  it("that was not signed says so, and can be gone back from", async () => {
    const { at } = await show(SETTINGS.route, true);
    at.mac.plan = () => answered(PLANS["route-none"]);
    at.mac.apply = () => answered(CHANGES.asks);
    at.mac.change = () => answered(CHANGES.asks);
    at.passkey.assert = async () => "not-given";
    await tap(/^No steps at all/, "radio");
    await tap("Sign and save");
    await tap("Use my passkey");
    expect(sheet().getByText("No passkey was given, so nothing is changed. Try again, or go back.")).toBeTruthy();
    await tap("Go back");
    expect(sheet().getByRole<HTMLInputElement>("radio", { name: /^No steps at all/ }).checked).toBe(true);
    expect(sheet().getByRole("button", { name: "Sign and save" })).toBeTruthy();
  });
  it("has the reason and the line for the Mac where nothing can be signed here", async () => {
    const { at } = await show(SETTINGS.route, true);
    at.mac.plan = () => answered(PLANS["route-plain"]);
    await tap(/^No steps at all/, "radio");
    expect(sheet().getByText("This page has no secure connection, so it cannot ask for your passkey.")).toBeTruthy();
    expect(sheet().getByText((_, one) => one?.tagName === "CODE" && one.textContent.startsWith("invariant config set methodology.pipeline"))).toBeTruthy();
    expect(sheet().getByRole("button", { name: "Copy" })).toBeTruthy();
    expect(sheet().getByText(/Nothing checks the work before it lands/)).toBeTruthy();
    expect(sheet().queryByRole("button", { name: "Sign and save" })).toBeNull();
    at.passkey.can = () => false;
    at.mac.plan = () => answered(PLANS["route-none"]);
    await tap(/^A small chore/, "radio");
    expect(sheet().getByText("This browser cannot ask for a passkey.")).toBeTruthy();
  });
});

describe("each kind of setting", () => {
  it("that always asks says so beside its field", async () => {
    const { at } = await show(SETTINGS.command, true);
    at.mac.plan = () => answered(PLANS.command);
    expect(sheet().getByText(/^Now:/).textContent).toBe("Now: make test. Every change here asks for your passkey.");
    fireEvent.change(sheet().getByRole("textbox"), { target: { value: "make check" } });
    await act(() => at.clock.pass(600));
    expect(sheet().getByText("It becomes: make check")).toBeTruthy();
    expect(sheet().getByRole("button", { name: "Sign and save" })).toBeTruthy();
  });
  it("that cannot be lowered says why and has nothing to press", async () => {
    await show(SETTINGS.kept, true);
    expect(sheet().getByText("Your documents are held to the strict form, so this stays on.")).toBeTruthy();
    expect(sheet().queryAllByRole("radio")).toEqual([]);
    expect(sheet().getAllByRole("button")).toEqual([sheet().getByRole("button", { name: "Close" })]);
  });
  it("that is only shown says so", async () => {
    await show(SETTINGS.rulings, true);
    expect(sheet().getByText("This is only shown. Nobody sets it by hand.")).toBeTruthy();
  });
  it("with a number has its limit off as a box, and says why a word is none", async () => {
    const { at } = await show(SETTINGS.cap, true);
    at.mac.plan = ({ value }) => answered(value === null ? PLANS["cap-none"] : PLANS["cap-word"]);
    await tap(/^No limit/, "checkbox");
    expect(sheet().getByRole<HTMLInputElement>("textbox").value).toBe("");
    expect(sheet().getByText(/Tasks can go on starting with nobody there/)).toBeTruthy();
    fireEvent.change(sheet().getByRole("textbox"), { target: { value: "many" } });
    await act(() => at.clock.pass(600));
    expect(sheet().getByRole<HTMLInputElement>("checkbox", { name: /^No limit/ }).checked).toBe(false);
    expect(sheet().getByText("Give a number, for example 12.")).toBeTruthy();
    await tap(/^No limit/, "checkbox");
    await tap(/^No limit/, "checkbox");
    expect(sheet().getByRole<HTMLInputElement>("textbox").value).toBe("6");
  });
  it("with hours is asked about once both are picked", async () => {
    const { at } = await show(SETTINGS.hours, true);
    at.mac.plan = () => answered(PLANS.hours);
    const pick = (name: string, value: string) =>
      act(async () => {
        fireEvent.change(sheet().getByRole("combobox", { name }), { target: { value } });
        await settled();
      });
    await pick("From", "8");
    expect(at.sent).toEqual([]);
    await pick("To", "20");
    expect(at.sent).toMatchObject([{ to: "plan", body: { value: "8-20" } }]);
    expect(sheet().getByText("It becomes: 8 to 20 o’clock")).toBeTruthy();
    expect(within(sheet().getByRole("combobox", { name: "To" })).getByRole("option", { name: "20 o’clock" })).toBeTruthy();
  });
  it("with several choices sends them all, in their order", async () => {
    const { at } = await show(SETTINGS.never, true);
    at.mac.plan = () => answered(PLANS["never-none"]);
    await tap(/^Fable/, "checkbox");
    await tap(/^Haiku/, "checkbox");
    await tap(/^Fable/, "checkbox");
    expect(at.sent.map((one) => (one.body as { value: string }).value)).toEqual(["haiku, fable", "fable", ""]);
  });
  it("with entries or names has a field that says how they are written", async () => {
    const { unmount } = await show(SETTINGS.vars, true);
    expect(sheet().getByRole<HTMLTextAreaElement>("textbox").value).toBe("{region: north, currency: EUR}");
    expect(sheet().getByText(/in one pair of curly brackets/)).toBeTruthy();
    unmount();
    await show(SETTINGS.allow, true);
    expect(sheet().getByText("Put a comma between two of them.")).toBeTruthy();
  });
  it("of the Mac's own says so and has no box for every project", async () => {
    await show(SETTINGS.week, true);
    expect(sheet().getByText("On this Mac")).toBeTruthy();
    expect(sheet().queryByRole("checkbox", { name: /projects/ })).toBeNull();
    expect(sheet().getByRole("textbox", { name: "New value, in %" })).toBeTruthy();
  });
  it("says where its value comes from, whose word it rests on, and its key under Technical details", async () => {
    await show(SETTINGS.cover, true);
    expect(sheet().getByText("Set in this project.")).toBeTruthy();
    expect(sheet().getByText("Signed by Ada on 12 December.")).toBeTruthy();
    const technical = sheet().getByText("Technical details").closest("details")!;
    expect(technical.textContent).toContain("methodology.gates.coverage_min");
    expect(technical.textContent).toContain("invariant.yaml");
  });
});

describe("where something goes wrong", () => {
  it("names the limit another one would cross, and offers nothing to save", async () => {
    const { at } = await show(SETTINGS.space, true);
    at.mac.plan = () => answered(PLANS["space-over"]);
    await act(async () => {
      fireEvent.change(sheet().getByRole("textbox"), { target: { value: "120" } });
      await settled();
    });
    await act(() => at.clock.pass(1000));
    expect(sheet().getByText("This may not be more than “Tell me when less is free than”, which is 100 GB. Raise that one first.")).toBeTruthy();
    expect(sheet().queryByText(/config\.yaml: /)).toBeNull();
    expect(sheet().queryByRole("button", { name: /^(Save|Use my passkey)/ })).toBeNull();
  });
  it("shows the refusal's words and keeps what was picked", async () => {
    const { at } = await show(SETTINGS.line, true);
    at.mac.plan = () => answered(PLANS["line-off"]);
    at.mac.apply = () => refused("This has changed since you looked at it. Nothing was saved.");
    await tap("Off", "radio");
    await tap("Save");
    expect(sheet().getByText("This has changed since you looked at it. Nothing was saved.")).toBeTruthy();
    expect(sheet().getByRole<HTMLInputElement>("radio", { name: "Off" }).checked).toBe(true);
  });
  it("says that it looks whether a change arrived, and what it found", async () => {
    const { at } = await show(SETTINGS.line, true);
    at.mac.plan = () => answered(PLANS["line-off"]);
    await tap("Off", "radio");
    await tap("Save");
    expect(sheet().getByText("The Mac did not answer. Looking whether the change arrived there.")).toBeTruthy();
    at.mac.change = () => refused("There is no such change.", 404);
    await act(() => at.clock.pass(5000));
    expect(sheet().getByText("The Mac did not answer and knows of no change. Nothing was saved.")).toBeTruthy();
  });
  it("says so while a plan or the setting does not come", async () => {
    const { at } = await show(SETTINGS.line, true);
    await tap("Off", "radio");
    expect(sheet().getByText("The Mac did not answer. Trying again.")).toBeTruthy();
    at.mac.plan = () => failed({ kind: "too-long" });
    await tap(/^Asks you first/, "radio");
    expect(sheet().getByText("This is too long to send. Make it shorter.")).toBeTruthy();
  });
  it("says why a setting an address names is not there, and closes", async () => {
    const { at, host, unmount } = await show(SETTINGS.line);
    at.mac.setting = refused("There is no such setting.", 404);
    act(() => host.here.replace({ project: BILLING, key: "gone" }));
    await act(settled);
    expect(sheet().getByText("There is no such setting.")).toBeTruthy();
    await tap("Close");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(window.location.search).toBe(`?${new URLSearchParams({ project: BILLING }).toString()}`);
    unmount();
  });
});
