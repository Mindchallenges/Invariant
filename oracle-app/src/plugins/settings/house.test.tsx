import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import settings from ".";
import type { Rule, RulePlanning, Rulebook } from "./entities/contract";
import { type AMac, BOOKS, CHANGES, FOUND, RULED, RULES, UNREACHED, aMacWith, answered, bodies, refused, settled } from "./tests/a-mac";

const BILLING = BOOKS.billing.project ?? "";
const WEBSITE = BOOKS["none-yet"].project ?? "";
/** One a program checks, with passes, and one an agent judges. */
const { warns: CHECKED, own: JUDGED } = RULES;
const SCREENS = { screens: ["settings", "rules", "rule", "signers"], documentBlocks: [], projectSheets: [] };
const ASKED = "No calls for you here. The rules hold until you change one, and every change asks for your passkey.";

const query = () => Object.fromEntries(new URLSearchParams(window.location.search));
const aMac = () => {
  const base = { ...aHost(), installed: SCREENS };
  const at = aMacWith(base);
  at.mac.book = (project) => answered(project === WEBSITE ? BOOKS["none-yet"] : BOOKS.billing);
  at.mac.rule = answered(CHECKED);
  at.mac.change = () => answered(CHANGES.asks);
  return { base, at };
};

async function show(path: string, asked: Record<string, string>, { base, at } = aMac()) {
  const { reader, sender, passkey } = at;
  return { at, ...(await showScreen(settings, path, { query: asked, host: { ...base, reader, sender, passkey } })) };
}
const list = async (book?: Rulebook, wanted: Record<string, string> = { project: BILLING }) => {
  const made = aMac();
  if (book !== undefined) made.at.mac.book = () => answered(book);
  return show("rules", wanted, made);
};
const one = async (rule: Rule = CHECKED, open?: string) => {
  const made = aMac();
  made.at.mac.rule = answered(rule);
  return show("rule", { project: rule.project, id: rule.id, ...(open === undefined ? {} : { act: open }) }, made);
};

const quiet = (then: () => unknown) => act(async () => (then(), await settled()));
const tap = (name: string | RegExp, role = "button") => quiet(() => fireEvent.click(screen.getByRole(role, { name })));
const type = async (at: AMac, name: string, value: string) => {
  await quiet(() => fireEvent.change(screen.getByRole("textbox", { name }), { target: { value } }));
  await act(() => at.clock.pass(600));
};
const sheet = () => within(screen.getByRole("dialog"));
const texts = () => document.body.textContent;
const heard = (button: HTMLElement) =>
  (button.getAttribute("aria-describedby") ?? "").split(" ").map((id) => document.getElementById(id)?.textContent ?? "").join(" ");
const plans = (at: AMac) => bodies(at, "/rulebook/plan") as RulePlanning[];

beforeEach(() => sessionStorage.clear());
afterEach(() => document.documentElement.style.removeProperty("--sheet-height"));

describe("the list of a project's house rules", () => {
  it("begins with the way back, the projects, and what is asked", async () => {
    await list();
    expect(screen.getByRole("link", { name: /Settings/ }).getAttribute("href")).toBe(`/settings?${new URLSearchParams({ project: BILLING }).toString()}`);
    expect(screen.getByRole("button", { name: "Billing" }).getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("House rules");
    expect(screen.getByText(ASKED)).toBeTruthy();
  });
  it("has what the user changed first: three, and the rest behind one row", async () => {
    await list();
    const changed = within(screen.getByRole("heading", { name: "Changed by you, 4" }).closest("section")!);
    expect(changed.getAllByRole("listitem").map((row) => row.textContent)).toEqual([
      "No sum is a float 2 files and 1 line have a standing pass. Only warns. By you, on 10 December.",
      "Tests are fast 1 file has a standing pass. By you, on 2 December.",
      "Sums are round Your own words. By you, on 1 December.",
      "1 more",
    ]);
    await tap("1 more");
    expect(changed.getAllByRole("listitem")).toHaveLength(5);
    await tap("Show fewer");
    expect(changed.getAllByRole("listitem")).toHaveLength(4);
  });
  it("has every topic, how its rules hold and how many, and opens it in place", async () => {
    const { host } = await list();
    const all = within(screen.getByRole("heading", { name: "All rules, by topic" }).closest("section")!);
    expect(all.getByText("How code is built").closest("summary")?.textContent).toBe("How code is built1 only warns.3");
    expect(all.getByText("Tests").closest("summary")?.textContent).toBe("TestsEvery one stops the work.2");
    await quiet(() => fireEvent.click(all.getByRole("button", { name: /^Names are whole words/, hidden: true })));
    expect(host.navigation.go).toHaveBeenCalledWith("rule", { project: BILLING, id: "code.names" });
  });
  it("draws no part for changes where there are none", async () => {
    await list(BOOKS["nothing-changed"]);
    expect(screen.queryByRole("heading", { name: /^Changed by you/ })).toBeNull();
    expect(screen.getByRole("heading", { name: "All rules, by topic" })).toBeTruthy();
  });
  it("shows another project after a tap", async () => {
    await list(undefined, {});
    await tap("Website");
    expect(query()).toEqual({ project: WEBSITE });
    expect(screen.queryByText(ASKED)).toBeNull();
    expect(screen.getByText("Website has no house rules yet. They are begun at the Mac. Until then no change is held to any.")).toBeTruthy();
  });
  it.each([["none-yet", "invariant guidelines adopt"], ["unread", "invariant check guidelines.ruleset_valid"], ["no-project", null]] as const)("says in the first line's place why there are none to show: %s", async (which, line) => {
    const book = BOOKS[which];
    const { host } = await list(book, {});
    expect(screen.getAllByText(book.unread ?? "")).toHaveLength(1);
    expect(texts()).not.toContain(ASKED);
    expect(screen.queryByRole("button", { name: "Add a rule" })).toBeNull();
    if (line === null) {
      await tap("To the settings");
      expect(host.navigation.go).toHaveBeenCalledWith("settings");
    } else expect(screen.getByText(line).closest("details")?.textContent).toContain("Technical details");
  });
  it("says of a project whose rules cannot be read so on its button too", async () => {
    await list(BOOKS["other-unread"]);
    expect(screen.getByRole("button", { name: "Billing, cannot be read" })).toBeTruthy();
    expect(screen.queryByText(/^The house rules of Billing cannot be read/)).toBeNull();
  });
  it("has the reason in the button's place where rules are in the older form", async () => {
    await list(BOOKS.older);
    expect(screen.getByText("No calls for you here. The rules hold until you change one.")).toBeTruthy();
    expect(screen.getByText(/^They are written in an older form/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Add a rule" })).toBeNull();
  });
  it("says alone that the project is gone, and leads to the settings", async () => {
    const made = aMac();
    made.at.mac.book = () => refused("This project is not here any more.", 404);
    const { host } = await show("rules", { project: "/gone" }, made);
    expect(screen.getByText("This project is not here any more.")).toBeTruthy();
    expect(screen.queryByText(ASKED)).toBeNull();
    await tap("To the settings");
    expect(host.navigation.go).toHaveBeenCalledWith("settings");
  });
  it("says of a project it goes to nothing of the one that is gone", async () => {
    const made = aMac();
    made.at.mac.book = (project) => (project === "/gone" ? refused("This project is not here any more.", 404) : new Promise(() => {}));
    const { host } = await show("rules", { project: "/gone" }, made);
    await quiet(() => host.here.replace({ project: BILLING }));
    expect(texts()).not.toContain("not here any more");
  });
  it("keeps what was read while the Mac does not answer, and says so where nothing was", async () => {
    const { at, unmount } = await list();
    at.mac.book = () => UNREACHED;
    await act(() => at.clock.pass(5000));
    expect(screen.getByText(ASKED)).toBeTruthy();
    unmount();
    const made = aMac();
    made.at.mac.book = () => UNREACHED;
    await show("rules", { project: BILLING }, made);
    expect(screen.getByText("The Mac did not answer. Trying again.")).toBeTruthy();
  });
});

describe("one rule", () => {
  it("has whose it is, its first line, what it asks and the table", async () => {
    await one();
    expect(screen.getByRole("link", { name: /House rules/ }).getAttribute("href")).toBe(`/rules?${new URLSearchParams({ project: BILLING }).toString()}`);
    expect(screen.getByRole("heading", { level: 2 }).previousElementSibling?.textContent).toBe("Billing, how code is built");
    expect(screen.getByText("No calls for you. It holds as it is until you change it.")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "What it asks" }).closest("section")?.textContent).toContain(CHECKED.asks);
    expect(within(screen.getByRole("table")).getAllByRole("row").map((row) => row.textContent)).toEqual([
      "How it holdsIt only warns.",
      "Who checks itA program checks each change.",
      "WhereEvery file that ends in .py or .ts, but for 1 place.",
      "SinceAs it is now since 3 December, by you.",
    ]);
    expect(screen.getByText("Technical details").closest("details")?.textContent).toContain("invariant guidelines show");
  });
  it("folds passes past three, and has no part where there are none", async () => {
    const { unmount } = await one();
    const passes = within(screen.getByRole("heading", { name: "Allowed to break it, 4" }).closest("section")!);
    expect(passes.getAllByRole("listitem").map((row) => row.textContent)).toEqual([
      "src/old.py Until somebody takes the pass out. By you, on 10 December.",
      "src/billing/tax.py One line of it. Until somebody takes the pass out. By you, on 8 December.",
      "src/by-hand.py Until somebody takes the pass out. Written into the rules by hand.",
      "1 more",
    ]);
    await tap("1 more");
    expect(screen.getByText("src/letters.py")).toBeTruthy();
    unmount();
    await one(JUDGED);
    expect(screen.queryByRole("heading", { name: /^Allowed to break it/ })).toBeNull();
  });
  it("has the four rows with the lock, or why each cannot be done", async () => {
    const { unmount } = await one(JUDGED);
    const change = () => within(screen.getByRole("heading", { name: "Change it" }).closest("section")!);
    expect(change().getAllByRole("button").map((row) => row.textContent)).toEqual([
      "Give a pass Asks for your passkey. One file.",
      "Make it looser Asks for your passkey. Only warn, or switch it off and keep it.",
      "Change its words Asks for your passkey. What it asks, or where it holds.",
      "Remove it Asks for your passkey. For good, in this project.",
    ]);
    unmount();
    await one(RULES["of-plug-ins"]);
    expect(change().queryAllByRole("button")).toEqual([]);
    expect(change().getAllByRole("listitem")[0]?.textContent).toBe("Give a pass The project’s list of plug-ins takes no pass for one of its rules. It is changed at the Mac.");
  });
  it("that is switched off says so, and why it gets no pass", async () => {
    await one(RULES.off);
    expect(screen.getByText("No calls for you. It is switched off until you change it.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /^Give a pass/ })).toBeNull();
    expect(screen.getByText("It is switched off, so it asks nothing anywhere. Switch it on again first.")).toBeTruthy();
    expect(screen.getByRole("button", { name: /^Switch it on again/ })).toBeTruthy();
  });
  it("that follows from a list takes a pass where its list does, and has the line for the list", async () => {
    await one(RULES["of-layers"]);
    expect(within(screen.getByRole("heading", { name: "Change it" }).closest("section")!).getAllByRole("button")).toHaveLength(1);
    expect(screen.getByText(/The list is changed at the Mac\.$/)).toBeTruthy();
    for (const { value } of RULES["of-layers"].technical) expect(screen.getByText("Technical details").closest("details")?.textContent).toContain(value);
  });
  it("in the older form is read, and changed at the Mac", async () => {
    await one(RULES.older);
    expect(screen.getByText(RULES.older.says)).toBeTruthy();
    expect(screen.queryByRole("button", { name: /^Change its words/ })).toBeNull();
  });
  it.each([["This rule is not in the house rules any more.", 404], ["The house rules of Billing cannot be read. Look at them on the Mac. Until then none can be changed here.", 409]])("says alone: %s", async (says, status) => {
    const { at, host } = await one(CHECKED, "pass");
    at.mac.rule = refused(says, status);
    await act(() => at.clock.pass(5000));
    expect(screen.getByText(says)).toBeTruthy();
    // No sheet over it, and nothing of the rule.
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(texts()).not.toContain("It holds as it is");
    await tap("To the house rules");
    expect(host.navigation.go).toHaveBeenCalledWith("rules", { project: BILLING });
  });
  it("shows the list where the address names none", async () => {
    await show("rule", { project: BILLING });
    expect(screen.getByText(ASKED)).toBeTruthy();
  });
});

describe("on a Mac", () => {
  beforeEach(() => document.documentElement.style.setProperty("--sheet-height", "100%"));
  it("the tapped rule stands beside the list, which stays", async () => {
    const { host } = await list();
    await tap(/^No sum is a float 2 files/);
    expect(query()).toEqual({ project: BILLING, id: CHECKED.id });
    expect(host.navigation.go).not.toHaveBeenCalled();
    expect(screen.getAllByRole("heading", { level: 2 }).map((one) => one.textContent)).toEqual(["House rules", "No sum is a float"]);
    expect(screen.queryByRole("link", { name: /House rules/ })).toBeNull();
    expect(document.querySelectorAll('[aria-current="true"]')).not.toHaveLength(0);
  });
});

describe("a pass", () => {
  it("is for one file unless a line is picked, and is asked about once it is filled in", async () => {
    const { at } = await one();
    at.mac.rulePlan = () => answered(RULED["pass-line"]);
    await tap(/^Give a pass/);
    expect(query()["act"]).toBe("pass");
    expect(sheet().getByRole("group", { name: "The rule stops asking there, from now on, until somebody takes the pass out." })).toBeTruthy();
    expect(sheet().getByRole<HTMLInputElement>("radio", { name: "One file" }).checked).toBe(true);
    expect(sheet().getByText("If the line changes, the rule asks again.")).toBeTruthy();
    expect(sheet().queryByRole("button", { name: "Sign and allow" })).toBeNull();
    expect(sheet().queryByText("The exact lines you sign")).toBeNull();
    await type(at, "Which file", " src/billing/sums.py ");
    expect(plans(at)).toEqual([]);
    await type(at, "Why", "It is generated.");
    expect(plans(at)).toEqual([{ project: BILLING, act: "pass", rule: CHECKED.id, path: "src/billing/sums.py", mark: null, level: null, title: null, asks: null, places: null, reason: "It is generated." }]);
    expect(sheet().getByText("It stands in the rules, with your name and the date.")).toBeTruthy();
    expect(heard(sheet().getByRole("button", { name: "Sign and allow" }))).toContain("It allows more, so it needs your passkey.");
    expect(sheet().getByText("The exact lines you sign").closest("details")?.textContent).toContain("  src/billing/sums.py\n");
  });
  it("for one line has the lines that break the rule now, each once", async () => {
    const { at } = await one(CHECKED, "pass");
    at.mac.lines = (path) => (path === "a.py" ? answered(FOUND.nothing) : answered(FOUND.some));
    at.mac.rulePlan = () => answered(RULED["pass-line"]);
    await tap("One line in a file", "radio");
    expect(sheet().queryByRole("group", { name: "Which line" })).toBeNull();
    await type(at, "Which file", "a.py");
    expect(sheet().getByText(FOUND.nothing.says ?? "")).toBeTruthy();
    await type(at, "Which file", "src/billing/sums.py");
    const lines = within(sheet().getByRole("group", { name: "Which line" }));
    expect(lines.getAllByRole("radio").map((ring) => ring.closest("label")?.parentElement?.textContent)).toEqual(["Lines 1 and 4a = float(net)", "Line 3c = float(net)"]);
    await type(at, "Why", "It is generated.");
    expect(plans(at)).toEqual([]);
    await tap("Lines 1 and 4", "radio");
    expect(plans(at)).toMatchObject([{ path: "src/billing/sums.py", mark: "mark-a = float(net)" }]);
    // Another file has other lines.
    await type(at, "Which file", "src/billing/tax.py");
    expect(sheet().getByRole<HTMLInputElement>("radio", { name: "Lines 1 and 4" }).checked).toBe(false);
  });
  it("says that the lines do not come, and looks again", async () => {
    const { at } = await one(CHECKED, "pass");
    await tap("One line in a file", "radio");
    await type(at, "Which file", "a.py");
    expect(sheet().getByText("The Mac did not answer. Trying again.")).toBeTruthy();
    at.mac.lines = () => answered(FOUND.some);
    await act(() => at.clock.pass(5000));
    expect(sheet().getByRole("group", { name: "Which line" })).toBeTruthy();
  });
  it("has the button waiting while it is looked at", async () => {
    const { at } = await one(JUDGED, "pass");
    at.mac.rulePlan = () => new Promise(() => {});
    await type(at, "Which file", "src/billing/sums.py");
    await type(at, "Why", "It is generated.");
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "One moment" }).disabled).toBe(true);
    expect(sheet().getByRole<HTMLInputElement>("textbox", { name: "Which file" }).disabled).toBe(false);
  });
  it.each(["stands", "has-pass", "not-looked-at", "line-moved", "not-unfit", "not-private", "not-unsaved", "not-under-way", "not-held", "not-unanswered", "not-pages"] as const)(
    "that cannot be made says why, with what was typed still there: %s",
    async (why) => {
      const { at } = await one(JUDGED, "pass");
      at.mac.rulePlan = () => answered(RULED[why]);
      await type(at, "Which file", "src/billing/sums.py");
      await type(at, "Why", "It is generated.");
      expect(sheet().getAllByText(RULED[why].refused ?? "")).toHaveLength(1);
      expect(sheet().getByRole<HTMLInputElement>("textbox", { name: "Which file" }).value).toBe("src/billing/sums.py");
      expect(sheet().queryByRole("button", { name: "Sign and allow" })).toBeNull();
      expect(sheet().getByRole("button", { name: "Try again" })).toBeTruthy();
    },
  );
  it("is not begun by Return in a field: what is signed gets a tap of its own", async () => {
    const { at } = await one(JUDGED, "pass");
    at.mac.rulePlan = () => answered(RULED.pass);
    await type(at, "Which file", "src/billing/sums.py");
    await type(at, "Why", "It is generated.");
    await quiet(() => fireEvent.submit(sheet().getByRole("textbox", { name: "Which file" }).closest("form")!));
    expect(bodies(at, "apply")).toEqual([]);
  });
  it("of a rule that takes none any more says why in the place of its fields", async () => {
    await one(RULES.off, "pass");
    expect(sheet().getByRole("status").textContent).toMatch(/^It is switched off, so it asks nothing anywhere\./);
    expect(sheet().queryAllByRole("textbox")).toEqual([]);
  });
  it("of a rule an agent judges is for a file alone", async () => {
    await one(JUDGED, "pass");
    expect(sheet().queryAllByRole("radio")).toEqual([]);
    expect(sheet().getByText(/^The rule stops asking there/)).toBeTruthy();
  });
  it("says why not, keeps what is typed, and is asked again", async () => {
    const { at } = await one(CHECKED, "pass");
    at.mac.rulePlan = () => answered(RULED["no-file"]);
    await type(at, "Which file", "src/billing/sums.py");
    await type(at, "Why", "It is generated.");
    expect(sheet().getByText(/^There is no such file in Billing\./)).toBeTruthy();
    expect(sheet().queryByRole("button", { name: "Sign and allow" })).toBeNull();
    at.mac.rulePlan = () => answered(RULED["pass-line"]);
    await tap("Try again");
    expect(sheet().getByRole("button", { name: "Sign and allow" })).toBeTruthy();
    expect(sheet().getByRole<HTMLInputElement>("textbox", { name: "Which file" }).value).toBe("src/billing/sums.py");
  });
  it("has the exact lines to copy where the Mac cannot write them, and its lines for the Mac", async () => {
    const { at } = await one(CHECKED, "pass");
    at.mac.rulePlan = () => answered(RULED["not-unwritable"]);
    await type(at, "Which file", "a.py");
    await type(at, "Why", "It is generated.");
    const exact = sheet().getByText("The exact lines").closest("details")!;
    expect(within(exact).getByRole("button", { name: "Copy" })).toBeTruthy();
    expect(sheet().queryByText("The exact lines you sign")).toBeNull();
    expect(sheet().getByText("Technical details").closest("details")?.textContent).toContain("invariant guidelines show");
  });
  it("has the reason and the line for the Mac in the button's place where nothing can be signed", async () => {
    const { at } = await one(CHECKED, "pass");
    at.mac.rulePlan = () => answered(RULED["remove-no-passkey"]);
    await type(at, "Which file", "a.py");
    await type(at, "Why", "It is generated.");
    expect(sheet().getByText("No passkey is registered for this page yet. Make one under “Who can sign”.")).toBeTruthy();
    expect(sheet().getByText((_, el) => el?.tagName === "CODE" && el.textContent.startsWith("invariant guidelines retire"))).toBeTruthy();
    expect(sheet().queryByRole("button", { name: "Sign and allow" })).toBeNull();
  });
});

describe("a task under way", () => {
  it("is warned of from the moment a sheet is open, once, and again at the passkey", async () => {
    const { at } = await one(RULES["under-way"], "pass");
    const WARNED = /^Be careful\. A task is under way in Billing\./;
    const warned = () => sheet().getAllByText((_, el) => el?.tagName === "P" && WARNED.test(el.textContent));
    expect(warned()).toHaveLength(1);
    at.mac.rulePlan = () => answered(RULED["looser-one"]);
    at.mac.apply = () => answered(CHANGES.asks);
    await type(at, "Which file", "a.py");
    await type(at, "Why", "It is generated.");
    expect(warned()).toHaveLength(1);
    expect(heard(sheet().getByRole("button", { name: "Sign and allow" }))).toMatch(WARNED);
    await tap("Sign and allow");
    expect(warned()).toHaveLength(1);
  });
});

describe("what can go wrong", () => {
  it.each(["looser-several", "looser-cannot-tell"] as const)("is the plan's word once there is one: %s", async (which) => {
    const { at } = await one(JUDGED, "hold");
    at.mac.rulePlan = () => answered(RULED[which]);
    await type(at, "Why", "Too many at once.");
    await tap("It only warns", "radio");
    expect(heard(sheet().getByRole("button", { name: "Sign and save" }))).toContain(RULED[which].warning);
  });
  it("is said in one warning where a rule is removed while a task is under way", async () => {
    await one(RULES["under-way"], "remove");
    expect(sheet().getAllByText((_, el) => el?.tagName === "P" && el.textContent === `Be careful. ${RULED["remove-one"].warning}`)).toHaveLength(1);
  });
});

describe("the passkey, and after it", () => {
  const filled = async () => {
    const shown = await one(CHECKED, "pass");
    shown.at.mac.rulePlan = () => answered(RULED["pass-line"]);
    await type(shown.at, "Which file", "src/billing/sums.py");
    await type(shown.at, "Why", "It is generated.");
    return shown;
  };
  it("shows the rule, how it was and how it becomes, and the exact lines there too", async () => {
    const { at } = await filled();
    at.mac.apply = () => answered(CHANGES.preparing);
    await tap("Sign and allow");
    expect(sheet().getByRole("heading", { level: 2 }).textContent).toBe("Your signature");
    expect(sheet().getByText("No sum is a float")).toBeTruthy();
    expect(sheet().getByText("Getting it ready to sign.")).toBeTruthy();
    expect(sheet().getByText("It asks here: src/billing/sums.py").tagName).toBe("S");
    // It names the lines its choice has.
    expect(sheet().getByText(/It asks nothing about lines 1 and 4 any more: a = float\(net\), in src\/billing\/sums\.py/).textContent).toContain(
      "The same line anywhere else in this file has the pass too.",
    );
    expect(sheet().getByText("Your signature is kept with the change. Without it, nothing changes.")).toBeTruthy();
    expect(sheet().getByText("The exact lines you sign")).toBeTruthy();
    at.mac.sign = () => answered({ ...CHANGES.working, says: "Writing it down." });
    await act(() => at.clock.pass(1000));
    await tap("Use my passkey");
    expect(sheet().getByText("Writing it down.")).toBeTruthy();
    // It is signed, so there is no way back from it.
    expect(sheet().queryByRole("button", { name: "Go back" })).toBeNull();
    at.mac.change = () => answered(CHANGES["rule-pass"]);
    await act(() => at.clock.pass(1000));
    expect(sheet().getByText("It may break the rule from now on: src/billing/sums.py")).toBeTruthy();
    expect(sheet().getByText("In Billing, from the next task on.")).toBeTruthy();
    expect(sessionStorage).toHaveLength(0);
    await tap("Done");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(query()).toEqual({ project: BILLING, id: CHECKED.id });
  });
  it("can be gone back from, with what was typed", async () => {
    const { at } = await filled();
    at.mac.apply = () => answered(CHANGES.asks);
    await tap("Sign and allow");
    await tap("Go back");
    expect(sheet().getByRole<HTMLTextAreaElement>("textbox", { name: "Why" }).value).toBe("It is generated.");
    expect(bodies(at, "decline")).toHaveLength(1);
  });
  it("shows the sheet anew where it is not what was shown, or was not signed, and looks at the rule", async () => {
    const { at } = await filled();
    at.mac.apply = () => refused("Something changed since this was shown. Nothing was written. Look again first.");
    const before = at.looks.filter((look) => look.startsWith("/rulebook/rule")).length;
    await tap("Sign and allow");
    expect(sheet().getByText(/^Something changed since this was shown\./)).toBeTruthy();
    expect(sheet().getByRole<HTMLInputElement>("textbox", { name: "Which file" }).value).toBe("src/billing/sums.py");
    expect(at.looks.filter((look) => look.startsWith("/rulebook/rule")).length).toBeGreaterThan(before);
    at.mac.apply = () => answered(CHANGES.asks);
    at.mac.change = () => answered({ ...CHANGES.declined, says: "Nobody signed in time. Nothing was changed." });
    await tap("Sign and allow");
    await act(() => at.clock.pass(1000));
    expect(sheet().getByText("Nobody signed in time. Nothing was changed.")).toBeTruthy();
  });
  it("that did not fit says so, and can be asked again", async () => {
    const { at } = await filled();
    at.mac.apply = () => answered(CHANGES.asks);
    at.mac.sign = () => refused("This passkey did not fit. Nothing was signed. Try again.");
    await tap("Sign and allow");
    await tap("Use my passkey");
    expect(sheet().getByText("This passkey did not fit. Nothing was signed. Try again.")).toBeTruthy();
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "Use my passkey" }).disabled).toBe(false);
  });
  it.each(["rule-unsaved", "rule-failed"] as const)("that wrote nothing says why on the sheet: %s", async (which) => {
    const { at } = await filled();
    at.mac.apply = () => answered(CHANGES.asks);
    at.mac.sign = () => answered(CHANGES[which]);
    await tap("Sign and allow");
    await tap("Use my passkey");
    expect(sheet().getByText(CHANGES[which].says)).toBeTruthy();
    expect(sheet().getByRole<HTMLTextAreaElement>("textbox", { name: "Why" }).value).toBe("It is generated.");
  });
  it("waits for another change of this device", async () => {
    const { at } = await filled();
    at.mac.apply = () => refused("Another change is still being made. Wait until it is done.");
    await tap("Sign and allow");
    expect(sheet().getByText("Another change is still being made. Wait until it is done.")).toBeTruthy();
    expect(sheet().getByRole<HTMLInputElement>("textbox", { name: "Which file" }).value).toBe("src/billing/sums.py");
  });
  it("looks for the change where the Mac stops answering, and never sends it twice", async () => {
    const { at } = await filled();
    at.mac.apply = () => UNREACHED;
    at.mac.change = () => UNREACHED;
    await tap("Sign and allow");
    expect(sheet().getByText("The Mac did not answer. Looking whether the change arrived there.")).toBeTruthy();
    at.mac.change = () => answered(CHANGES["rule-pass"]);
    await act(() => at.clock.pass(5000));
    expect(sheet().getByText(CHANGES["rule-pass"].says)).toBeTruthy();
    expect(bodies(at, "apply")).toHaveLength(1);
  });
  it("outlives a reload with what was typed, and is put away by closing it", async () => {
    const { unmount } = await filled();
    const text = sessionStorage.getItem("oracle.house-rule")!;
    unmount();
    // Loaded again, the page takes nothing away before it goes.
    sessionStorage.setItem("oracle.house-rule", text);
    const { at } = await one(CHECKED, "pass");
    expect(sheet().getByRole<HTMLInputElement>("textbox", { name: "Which file" }).value).toBe("src/billing/sums.py");
    at.mac.rulePlan = () => answered(RULED["pass-line"]);
    await tap("Close");
    expect(sessionStorage).toHaveLength(0);
    await tap(/^Make it stricter or looser/);
    expect(sheet().getByRole<HTMLTextAreaElement>("textbox", { name: "Why" }).value).toBe("");
  });
});

describe("how it holds", () => {
  it("has each way with what it means, and asks once one is picked", async () => {
    const { at } = await one(JUDGED, "hold");
    at.mac.rulePlan = () => answered(RULED.looser);
    const ways = within(sheet().getByRole("group", { name: "How should it hold?" }));
    expect(ways.getAllByRole("radio").map((ring) => ring.closest("label")?.parentElement?.textContent)).toEqual([
      "It stops the worknow",
      "It only warnsIt still looks and reports, but stops nothing.",
      "Switched off, but keptNobody looks, and you can switch it on again.",
    ]);
    expect(sheet().getByText("What lands in the meantime is never asked about.")).toBeTruthy();
    await type(at, "Why", "Too many at once.");
    expect(plans(at)).toEqual([]);
    await tap("It only warns", "radio");
    expect(plans(at)).toMatchObject([{ act: "hold", level: "warn" }]);
    expect(sheet().getByRole("button", { name: "Sign and save" })).toBeTruthy();
  });
  it("says of a way that is not open why, and it cannot be picked", async () => {
    await one(RULES.checkpoint, "hold");
    expect(sheet().getAllByRole("radio")).toHaveLength(2);
    expect(sheet().getByText("It says itself which finds stop the work, so it cannot only warn.")).toBeTruthy();
  });
});

describe("its words", () => {
  it("are the ones there are until they are changed, with what goes and what comes", async () => {
    const { at } = await one(JUDGED, "words");
    at.mac.rulePlan = ({ places }) => answered(places === null ? RULED.words : RULED["words-and-places"]);
    const words = () => sheet().getByRole<HTMLTextAreaElement>("textbox", { name: "The words" });
    expect(words().value).toBe(JUDGED.asks);
    expect(sheet().getByRole<HTMLInputElement>("textbox", { name: "Where it holds" }).value).toBe("src/**");
    await type(at, "Why", "Once is enough.");
    expect(plans(at)).toEqual([]);
    await type(at, "The words", "A sum is rounded once, at its end.");
    expect(plans(at)).toMatchObject([{ act: "words", asks: "A sum is rounded once, at its end.", places: null }]);
    expect(sheet().getByText((_, el) => el?.tagName === "S").textContent).toBe(JUDGED.asks);
    await type(at, "Where it holds", "src/billing/**, lib/**");
    expect(sheet().getByText("Not there any more: src/**.")).toBeTruthy();
    expect(sheet().getByText("There from now on: src/billing/**, lib/**.")).toBeTruthy();
    expect(plans(at).at(-1)).toMatchObject({ places: "src/billing/**, lib/**" });
  });
  it("of a rule that is switched off are said to hold nobody yet, at the passkey and at the end too", async () => {
    const { at } = await one(RULES.off, "words");
    at.mac.rulePlan = () => answered(RULED["words-off"]);
    at.mac.apply = () => answered(CHANGES.asks);
    at.mac.sign = () => answered(CHANGES["rule-words-off"]);
    expect(sheet().getByText("It is switched off, so nobody is held to the new words until you switch it on.")).toBeTruthy();
    await type(at, "The words", "Through its door alone.");
    await type(at, "Why", "Once is enough.");
    await tap("Sign and save");
    expect(sheet().getByText(/It is switched off, so nobody is held to it until you switch it on\./)).toBeTruthy();
    await tap("Use my passkey");
    expect(sheet().getByText("The rule has your words now. It is switched off, so nobody is held to it until you switch it on.")).toBeTruthy();
    expect(sheet().getByText("In Billing.")).toBeTruthy();
    expect(texts()).not.toContain("from the next task on");
  });
});

describe("what a sheet of each act has of its own", () => {
  it.each(["pass", "hold", "words"] as const)("the warning by the button and no way back beside it: %s", async (act) => {
    await one({ ...RULES["under-way"], acts: RULES["under-way"].acts.map((row) => ({ ...row, why_not: null })) }, act);
    expect(screen.getByRole("dialog").querySelector("form")?.firstElementChild?.textContent).not.toMatch(/^Be careful\./);
    expect(sheet().queryByRole("button", { name: "Go back" })).toBeNull();
  });
});

describe("removing it", () => {
  it("has its warning first, needs a reason, and ends at the list", async () => {
    const { at, host } = await one(CHECKED, "remove");
    at.mac.rulePlan = () => answered(RULED.remove);
    at.mac.apply = () => answered(CHANGES.asks);
    at.mac.sign = () => answered(CHANGES["rule-remove"]);
    expect(sheet().getAllByText(/No work is held to this rule any more\./)).toHaveLength(1);
    expect(sheet().getByText(/^It goes to the list of removed rules/)).toBeTruthy();
    await type(at, "Why", "Nobody needs it.");
    expect(heard(sheet().getByRole("button", { name: "Sign and remove" }))).toContain("No work is held to this rule any more.");
    await tap("Sign and remove");
    at.mac.rule = refused("This rule is not in the house rules any more.", 404);
    await tap("Use my passkey");
    // The rule is gone under it, and the sheet says what came of it.
    expect(sheet().getByText("The rule is removed.")).toBeTruthy();
    await tap("Done");
    expect(host.navigation.instead).toHaveBeenCalledWith("rules", { project: BILLING });
  });
  it("can be left without a word", async () => {
    await one(CHECKED, "remove");
    await tap("Go back");
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});

describe("a new rule", () => {
  it("has its five fields, and stands in the list once it is signed", async () => {
    const { at } = await list();
    at.mac.rulePlan = () => answered(RULED.add);
    at.mac.apply = () => answered(CHANGES.asks);
    at.mac.sign = () => answered(CHANGES["rule-add"]);
    await tap("Add a rule");
    expect(sheet().getByText("Every change after this one is held to it.")).toBeTruthy();
    expect(sheet().getByText("An agent judges each change by it. A rule that a program checks is added at the Mac.")).toBeTruthy();
    await type(at, "Its name", "Money is whole");
    await type(at, "What it asks", "Cents, never a fraction.");
    await type(at, "Where it holds", "src/**");
    await type(at, "Why", "We lost a cent.");
    expect(plans(at)).toEqual([]);
    expect(within(sheet().getByRole("group", { name: "How it holds" })).getAllByRole("radio").map((ring) => ring.closest("label")?.parentElement?.textContent)).toEqual([
      "It stops the work",
      "It only warnsA good start for a new rule on old code.",
    ]);
    await tap("It only warns", "radio");
    expect(plans(at)).toEqual([{ project: BILLING, act: "add", rule: null, path: null, mark: null, level: "warn", title: "Money is whole", asks: "Cents, never a fraction.", places: "src/**", reason: "We lost a cent." }]);
    await tap("Sign and add");
    expect(sheet().getByText("Dates have their year")).toBeTruthy();
    const before = at.looks.length;
    await tap("Use my passkey");
    expect(sheet().getByText("The rule is added.")).toBeTruthy();
    expect(at.looks.slice(before)).toContain(`/rulebook?${new URLSearchParams({ project: BILLING }).toString()}`);
    await tap("Done");
    await waitFor(() => expect(query()).toEqual({ project: BILLING }));
  });
});
