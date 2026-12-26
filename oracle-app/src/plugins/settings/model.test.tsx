import { act, fireEvent, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import settings from ".";
import type { TaskModel } from "./entities/contract";
import { CHANGES, PLANS, TASKS, UNREACHED, aMacWith, answered, bodies, refused, settled } from "./tests/a-mac";

const TASK = TASKS.free;
const WITH_LINES = { screens: ["", "project", "settings", "model"], documentBlocks: [], projectSheets: [] };

/** The screen of one waiting task, over a Mac moved by hand. */
async function show(task: TaskModel = TASK, installed = WITH_LINES) {
  const base = { ...aHost(), installed };
  const at = aMacWith(base);
  at.mac.task = answered(task);
  at.mac.workPlan = ({ model, effort }) => answered(effort === "xhigh" ? PLANS["task-both"] : model === "fable" ? PLANS["task-bigger"] : PLANS["task-smaller"]);
  const { reader, sender, passkey } = at;
  const shown = await showScreen(settings, "model", { query: { stop: task.stop }, host: { ...base, reader, sender, passkey } });
  return { at, ...shown };
}

const tap = async (name: string | RegExp, role = "button") => {
  await act(async () => {
    fireEvent.click(screen.getByRole(role, { name }));
    await settled();
  });
};
const list = (name: string) => within(screen.getByRole("group", { name }));
const texts = (name: string) => list(name).getAllByRole("radio").map((ring) => ring.closest("label")?.textContent.replace(/\s+/g, " ").trim());
const lists = () => screen.queryAllByRole("radio");

beforeEach(() => sessionStorage.clear());

describe("a waiting task's screen", () => {
  it("belongs to the lines, and has no tab of its own", () => {
    expect(settings.screens.map(({ path, tab }) => [path, tab])).toEqual([
      ["settings", undefined],
      ["model", ""],
      ["devices", "settings"],
      ["rules", "settings"],
      ["rule", "settings"],
    ]);
    expect(settings.tabs).toHaveLength(1);
  });
  it("has the way back to the line, the task, and both lists with what holds today", async () => {
    await show();
    const back = screen.getByRole("link", { name: "Billing" });
    expect(back.getAttribute("href")).toBe(`/project?${new URLSearchParams({ project: TASK.project }).toString()}`);
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("Send the invoice again");
    expect(screen.getByText("What this task works with once its turn comes.")).toBeTruthy();
    expect(texts("Model")).toEqual([
      "As the project has it: Opus now",
      "Sonnet Smaller and faster.",
      "Fable Bigger. It spends more of the week’s budget. Asks for your passkey.",
    ]);
    expect(texts("Effort")).toEqual([
      "As the project has it: High now",
      "Low",
      "Medium",
      "Extra high Asks for your passkey.",
      "Highest Asks for your passkey.",
    ]);
    expect(list("Model").getByRole<HTMLInputElement>("radio", { name: /^As the project has it/ }).checked).toBe(true);
  });
  it("has no button before something else is picked, and none once it is picked back", async () => {
    await show();
    const button = () => screen.queryByRole("button", { name: /Save|save/ });
    expect(button()).toBeNull();
    await tap(/^Sonnet/, "radio");
    expect(button()?.textContent).toBe("Save");
    await tap(/^As the project has it: Opus/, "radio");
    expect(button()).toBeNull();
  });
  it("saves a smaller one at once, and leads back to the line", async () => {
    const { at, host } = await show();
    at.mac.apply = () => answered(CHANGES["task-saved"]);
    await tap(/^Sonnet/, "radio");
    await tap("Save");
    expect(bodies(at, "task/plan")).toEqual([{ stop: TASK.stop, model: "sonnet", effort: null }]);
    expect(screen.getByText("Changed to Sonnet, high effort.")).toBeTruthy();
    expect(screen.getByText("In Billing, when its turn comes.")).toBeTruthy();
    expect(lists()).toEqual([]);
    await tap("Done");
    expect(host.navigation.go).toHaveBeenCalledWith("project", { project: TASK.project });
  });
  it("says why a bigger one asks, by the one button for both lists", async () => {
    const { at } = await show();
    await tap(/^Fable/, "radio");
    await tap(/^Extra high/, "radio");
    const button = screen.getByRole("button", { name: "Sign and save" });
    const said = (button.getAttribute("aria-describedby") ?? "").split(" ").map((id) => document.getElementById(id)?.textContent ?? "");
    expect(said).toContain("It is bigger than the project’s own, so it needs your passkey.");
    at.mac.apply = () => answered(CHANGES["task-asks"]);
    at.mac.sign = () => answered(CHANGES["task-signed"]);
    await tap("Sign and save");
    const step = document.activeElement?.textContent ?? "";
    expect(step).toContain("In BillingBefore: Opus, high effortAfter: Fable, extra high effort");
    // Of which task is still said.
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("Send the invoice again");
    expect(step).toContain("Your signature is kept with the task. Without it nothing is changed: the task keeps the model and the effort it has.");
    await tap("Use my passkey");
    expect(bodies(at, "sign")).toHaveLength(1);
    expect(screen.getByText("Changed to Fable, high effort.")).toBeTruthy();
  });
  it("says of a model that always asks that it does", async () => {
    const { at } = await show(TASKS.own);
    at.mac.workPlan = () => answered(PLANS["task-always"]);
    expect(list("Model").getByRole<HTMLInputElement>("radio", { name: /^Fable/ }).checked).toBe(true);
    await tap(/^Medium/, "radio");
    expect(screen.getByText("This model always needs your passkey.")).toBeTruthy();
  });
  it("can be gone back from at the passkey, with both picks still there", async () => {
    const { at } = await show();
    at.mac.apply = () => answered(CHANGES["task-asks"]);
    at.mac.change = () => answered(CHANGES["task-asks"]);
    await tap(/^Fable/, "radio");
    await tap(/^Low/, "radio");
    await tap("Sign and save");
    await tap("Go back");
    expect(screen.getByRole<HTMLInputElement>("radio", { name: /^Fable/ }).checked).toBe(true);
    expect(screen.getByRole<HTMLInputElement>("radio", { name: /^Low/ }).checked).toBe(true);
    expect(bodies(at, "decline")).toHaveLength(1);
  });
  it("tells the Mac when it is left at the passkey, so the next change can begin", async () => {
    const { at, unmount } = await show();
    at.mac.apply = () => answered(CHANGES["task-asks"]);
    await tap(/^Fable/, "radio");
    await tap("Sign and save");
    unmount();
    expect(bodies(at, "decline")).toHaveLength(1);
    expect(sessionStorage).toHaveLength(0);
  });
  it("has the reason and the line for the Mac where no passkey can be asked", async () => {
    const { at } = await show();
    at.mac.workPlan = () => answered(PLANS["task-plain"]);
    await tap(/^Fable/, "radio");
    expect(screen.getByText("This page has no secure connection, so it cannot ask for your passkey.")).toBeTruthy();
    expect(screen.getByText((_, one) => one?.tagName === "CODE" && one.textContent.startsWith("invariant queue model Q7"))).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Sign and save" })).toBeNull();
  });
});

describe("tasks that are done as one", () => {
  const JOINED = TASKS.joined;
  const under = () => screen.getByRole("heading", { level: 2 }).parentElement;
  const SAID = "and 2 more tasks, done as one: “Print the letters” and “Sort the letters by day”.";

  it("are named in one sentence under the title, before anything is picked", async () => {
    await show(JOINED);
    expect(under()?.textContent).toBe(`Send the letters${SAID}What these tasks work with once their turn comes.`);
    expect(screen.queryByRole("list")).toBeNull();
  });
  it.each([
    [["Print the letters"], "“Print the letters”."],
    [["Print the letters", "Fold them", "Post them"], "“Print the letters”, “Fold them” and “Post them”."],
  ])("have every title in it: %j", async (joined, said) => {
    await show({ ...JOINED, more: "and more, done as one:", joined });
    expect(screen.getByText(`and more, done as one: ${said}`)).toBeTruthy();
  });
  it("are named at the passkey too, and at the end", async () => {
    const { at } = await show(JOINED);
    at.mac.workPlan = () => answered(PLANS["task-joined"]);
    at.mac.apply = () => answered(CHANGES["task-asks"]);
    at.mac.sign = () => answered(CHANGES["task-joined"]);
    await tap(/^Fable/, "radio");
    await tap("Sign and save");
    expect(screen.getByText(SAID)).toBeTruthy();
    expect(screen.getByText("In Billing, for all 3 tasks")).toBeTruthy();
    expect(screen.getByText("Your signature is kept with the tasks. Without it nothing is changed: the tasks keep the model and the effort they have.")).toBeTruthy();
    await tap("Use my passkey");
    expect(screen.getByText("Changed to Fable, high effort, for all 3 tasks.")).toBeTruthy();
    expect(screen.getByText("In Billing, when their turn comes.")).toBeTruthy();
    expect(screen.getByText(SAID)).toBeTruthy();
  });
  it("are not spoken of where a task is alone", async () => {
    await show();
    expect(screen.queryByRole("list")).toBeNull();
    expect(under()?.textContent).toBe("Send the invoice againWhat this task works with once its turn comes.");
  });
});

describe("a task that cannot be changed", () => {
  const LINE = "What this task works with once its turn comes.";
  it("says why under its title and nothing that is untrue then, also where it started meanwhile", async () => {
    const { at } = await show();
    expect(screen.getByText(LINE)).toBeTruthy();
    await tap(/^Fable/, "radio");
    expect(at.busy.held()).toBe(true);
    at.mac.task = answered(TASKS["under-way"]);
    await act(() => at.clock.pass(5000));
    expect(screen.getAllByText("It is under way, so it goes on with what it has.")).toHaveLength(1);
    expect(screen.getByRole("heading", { level: 2 }).parentElement?.textContent).toBe(
      "Name the filesIt is under way, so it goes on with what it has.",
    );
    expect(screen.queryByText(LINE)).toBeNull();
    expect([...lists(), ...screen.queryAllByRole("button")]).toEqual([]);
    expect(at.busy.held()).toBe(false);
  });
  it("says it once where that is also why the change ended at the passkey", async () => {
    const { at } = await show();
    at.mac.apply = () => answered(CHANGES["task-asks"]);
    await tap(/^Fable/, "radio");
    await tap("Sign and save");
    at.mac.task = answered(TASKS["under-way"]);
    await act(() => at.clock.pass(5000));
    const reason = TASKS["under-way"].fixed ?? "";
    at.mac.sign = () => answered({ ...CHANGES["task-moved"], says: reason });
    await tap("Use my passkey");
    expect(screen.queryByRole("button", { name: "Use my passkey" })).toBeNull();
    expect(screen.getAllByText(reason)).toHaveLength(1);
  });
  it("says why nothing was saved below, where that is another reason", async () => {
    const { at } = await show();
    at.mac.apply = () => answered(CHANGES["task-asks"]);
    await tap(/^Fable/, "radio");
    await tap("Sign and save");
    at.mac.task = answered(TASKS["under-way"]);
    await act(() => at.clock.pass(5000));
    at.mac.sign = () => answered(CHANGES["task-moved"]);
    await tap("Use my passkey");
    expect(screen.getByText(TASKS["under-way"].fixed ?? "")).toBeTruthy();
    expect(screen.getByText("Something changed since this was shown. Nothing was written. Look again first.")).toBeTruthy();
  });
  it("says that it cannot be read while that is so, and has what was picked again after it", async () => {
    const { at } = await show();
    await tap(/^Fable/, "radio");
    at.mac.task = refused("What this task works with cannot be read. Look at it on the Mac.");
    await act(() => at.clock.pass(5000));
    expect(screen.getAllByText("What this task works with cannot be read. Look at it on the Mac.")).toHaveLength(1);
    expect(screen.queryByText(LINE)).toBeNull();
    expect(lists()).toEqual([]);
    at.mac.task = answered(TASK);
    await act(() => at.clock.pass(10_000));
    expect(screen.getByRole<HTMLInputElement>("radio", { name: /^Fable/ }).checked).toBe(true);
  });
  it("keeps what it shows where the Mac only did not answer", async () => {
    const { at } = await show();
    at.mac.task = UNREACHED;
    await act(() => at.clock.pass(5000));
    expect(screen.getByText(LINE)).toBeTruthy();
    expect(lists()).not.toEqual([]);
  });
  it("says why nothing was changed where it moved on in between", async () => {
    const { at } = await show();
    await tap(/^Sonnet/, "radio");
    at.mac.apply = () => answered(CHANGES["task-moved"]);
    await tap("Save");
    expect(screen.getByText("Something changed since this was shown. Nothing was written. Look again first.")).toBeTruthy();
    expect(screen.getByRole<HTMLInputElement>("radio", { name: /^Sonnet/ }).checked).toBe(true);
  });
  it("is gone from the line, whether it was read before or not", async () => {
    const { at, unmount } = await show();
    const gone = refused("This task is not on the line any more.", 404);
    at.mac.task = gone;
    await act(() => at.clock.pass(5000));
    expect(screen.getAllByText("This task is not on the line any more.")).toHaveLength(1);
    expect(screen.queryByText(LINE)).toBeNull();
    expect(lists()).toEqual([]);
    unmount();
    const other = { ...aHost(), installed: WITH_LINES };
    const mac = aMacWith(other);
    mac.mac.task = gone;
    const { host } = await showScreen(settings, "model", { query: { stop: "gone" }, host: { ...other, reader: mac.reader } });
    expect(screen.getByRole("status").textContent).toBe("This task is not on the line any more.");
    await tap("To the lines");
    expect(host.navigation.go).toHaveBeenCalledWith("");
  });
  it("says that the Mac did not answer while there is nothing to show", async () => {
    await showScreen(settings, "model", { query: { stop: TASK.stop } });
    expect(screen.getByRole("status").textContent).toBe("The Mac did not answer. Trying again.");
  });
  it("leads to the lines where the address names none", async () => {
    const { host } = await showScreen(settings, "model");
    expect(host.navigation.instead).toHaveBeenCalledWith("");
  });
  it("leads to the settings where the app was built without the lines", async () => {
    const { at, host } = await show(TASK, { screens: ["settings", "model"], documentBlocks: [], projectSheets: [] });
    expect(screen.queryByRole("link", { name: "Billing" })).toBeNull();
    at.mac.apply = () => answered(CHANGES["task-saved"]);
    await tap(/^Sonnet/, "radio");
    await tap("Save");
    await tap("Done");
    expect(host.navigation.go).toHaveBeenCalledWith("settings", { project: TASK.project });
  });
});
