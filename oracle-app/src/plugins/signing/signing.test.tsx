import { act, fireEvent, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import signing from ".";
import { type Signers, type Signoff, getSigningSigners } from "./entities/contract";
import {
  APPROVED, ASKED_INSTEAD, ASKS, DECLINED, ENDED, FILE, LAPTOP, PHONE, PLAIN, QUIET, REMOVED, SIGNED, SIGNERS, SIGNOFF, TABLET,
  UNREACHED, aMacWith, answered, bodies, later, refused, settled,
} from "./tests/a-desk";

const EVERYWHERE = { screens: ["", "settings", "signoff", "signers"], documentBlocks: [], projectSheets: [] };

async function show(path: "signoff" | "signers", set: (at: ReturnType<typeof aMacWith>) => void = () => {}, query = {}) {
  const base = aHost();
  const at = aMacWith(base);
  set(at);
  const { reader, sender, passkey } = at;
  return { at, ...(await showScreen(signing, path, { query, host: { ...base, installed: EVERYWHERE, reader, sender, passkey } })) };
}
const signoff = (request: Signoff = SIGNOFF, set: (at: ReturnType<typeof aMacWith>) => void = () => {}) =>
  show("signoff", (at) => (((at.mac["/request"] = () => answered(request)), set(at))), { id: SIGNOFF.id });
const signers = (all: Signers = SIGNERS, set: (at: ReturnType<typeof aMacWith>) => void = () => {}) =>
  show("signers", (at) => (((at.mac["/signers"] = () => answered(all)), set(at))));

const press = async (element: HTMLElement) => {
  await act(async () => {
    fireEvent.click(element);
    await settled();
  });
};
const tap = (name: string | RegExp) => press(screen.getByRole("button", { name }));
const type = (field: HTMLElement, value: string) => fireEvent.change(field, { target: { value } });
const sheet = () => within(screen.getByRole("dialog"));
const text = () => document.body.textContent ?? "";
const inOrder = (...parts: string[]) => {
  let from = 0;
  for (const part of parts) {
    const at = text().indexOf(part, from);
    expect(at, `"${part}" after ${text().slice(Math.max(0, from - 40), from)}`).toBeGreaterThanOrEqual(0);
    from = at + part.length;
  }
};
const wayOf = (title: string) => {
  const row = screen.getAllByText(title).map((one) => one.closest("details")).find((one) => one !== null)!;
  return { row, inside: within(row), open: () => act(async () => void (row.open = true)) };
};
const describedBy = (element: HTMLElement) =>
  (element.getAttribute("aria-describedby") ?? "").split(" ").map((id) => document.getElementById(id)?.textContent ?? "").join(" ").trim();

beforeEach(() => sessionStorage.clear());

describe("the feature", () => {
  it("has two screens and no tab of its own", () => {
    expect([signing.id, signing.tabs]).toEqual(["oracle-signing", []]);
    expect(signing.screens.map(({ path, title, tab }) => [path, title, tab])).toEqual([
      ["signoff", "A sign-off", ""],
      ["signers", "Who can sign", "settings"],
    ]);
  });
});

describe("what you are asked to allow", () => {
  it("stands in the board's order, with nothing to open before what follows is read", async () => {
    await signoff();
    inOrder(
      "All lines", "Billing asks for your sign-off, 12 minutes ago", SIGNOFF.title, SIGNOFF.says,
      "What it does", SIGNOFF.does, "Permanent.", "It is written down with the task",
      "More about this choice", "When it is right, what is not checked, and how it is undone.",
      "Who asks, and why", SIGNOFF.who, SIGNOFF.reason!,
      "What you sign", "Rule", "Open/closed", "Signed by", "Ada", "The exact lines you sign",
      "Sign with your passkey", "Decline",
      "Other ways through", "Fix the cause", "Not possible here",
      "What each answer means",
      "If you sign, what is shown above is written and the agent carries on.",
      "If you decline, nothing is written: the work stops and the agent reads your note.",
      "If you do neither, nothing is written, and the request ends in 23 hours.",
      "Technical details",
    );
    expect(screen.getByRole("heading", { name: SIGNOFF.title })).toBeTruthy();
    expect(screen.getByRole("link", { name: "All lines" }).getAttribute("href")).toBe("/");
    const frame = screen.getByText("Permanent.");
    expect(frame.closest("details")).toBeNull();
    const more = screen.getByText("More about this choice").closest("details")!;
    expect(more.open).toBe(false);
    expect(more.textContent).toContain("It cannot be undone once the work has landed.");
    const exact = screen.getByText("The exact lines you sign").closest("details")!;
    expect([...exact.querySelectorAll("code")].map((line) => line.textContent)).toEqual(SIGNOFF.lines);
    expect(screen.getAllByRole("row").map((row) => row.textContent)).toContain("Passone-time, for this one landing");
  });
  it("shows its lines open where the engine has no words for them, and leaves out what is not there", async () => {
    await signoff({ ...SIGNOFF, signs: [], more: [], follows: null, recorded: null, reason: null, others: null, project: null, name: null, tint: null });
    expect(screen.queryByRole("table")).toBeNull();
    expect(screen.getByText(SIGNOFF.lines[0]!).closest("details")).toBeNull();
    for (const gone of ["The exact lines you sign", "More about this choice", "Other ways through", "Permanent."]) {
      expect(screen.queryByText(gone)).toBeNull();
    }
    expect(text()).toContain("This Mac asks for your sign-off");
  });
  it("counts down in the unit a reader would use", async () => {
    const { unmount } = await signoff({ ...SIGNOFF, ends: 1000 + 61 * 1 });
    expect(text()).toContain("the request ends in 1 minute.");
    unmount();
    await signoff({ ...SIGNOFF, ends: 1000 });
    expect(text()).toContain("the request ends in less than a minute.");
  });
  it("has what can go wrong directly above the button, and heard with it", async () => {
    await signoff({ ...SIGNOFF, warning: "Nothing checks the work before it lands." });
    expect(describedBy(screen.getByRole("button", { name: "Sign with your passkey" }))).toContain("Nothing checks the work before it lands.");
  });
  it("leads to the lines where the address names none, and says why one is not there", async () => {
    const { host, unmount } = await show("signoff");
    expect(host.navigation.instead).toHaveBeenCalledWith("");
    unmount();
    const gone = await show("signoff", (at) => (at.mac["/request"] = () => refused("There is no such request.", 404)), { id: "gone" });
    expect(screen.getByRole("status").textContent).toBe("There is no such request.");
    await tap("To the lines");
    expect(gone.host.navigation.go).toHaveBeenCalledWith("");
  });
  it("says that the Mac did not answer while there is nothing to show", async () => {
    await show("signoff", (at) => (at.mac["/request"] = () => UNREACHED), { id: "a" });
    expect(screen.getByRole("status").textContent).toBe("The Mac did not answer. Trying again.");
  });
});

describe("signing it", () => {
  it("is one tap and one passkey, and then a sheet that says what was signed", async () => {
    const slow = later<Signoff>();
    const { at, host } = await signoff(SIGNOFF, (one) => (one.mac["/sign"] = slow.say));
    await tap("Sign with your passkey");
    const waits = screen.getByRole<HTMLButtonElement>("button", { name: "One moment" });
    expect(waits.disabled).toBe(true);
    expect(screen.getByRole<HTMLButtonElement>("button", { name: "Decline" }).disabled).toBe(true);
    await press(waits);
    await act(async () => (slow.come(answered(SIGNED)), await settled()));
    expect(bodies(at, "/sign")).toHaveLength(1);
    expect(screen.getByRole("dialog", { name: "A one-time pass" })).toBeTruthy();
    expect(sheet().getByText("Signed as Ada")).toBeTruthy();
    const said = screen.getByRole("dialog").textContent!;
    expect(said.indexOf("the agent carries on")).toBeLessThan(said.indexOf("Invoice export"));
    expect(said.indexOf("Invoice export")).toBeLessThan(said.indexOf("named under Inspections"));
    await press(sheet().getByRole("button", { name: "Done" }));
    expect(host.navigation.go).toHaveBeenCalledWith("");
  });
  it("leaves the screen saying it where the sheet is only closed", async () => {
    const { host } = await signoff(SIGNOFF, (at) => (at.mac["/sign"] = () => answered(SIGNED)));
    await tap("Sign with your passkey");
    await press(sheet().getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(host.navigation.go).not.toHaveBeenCalled();
    expect(text()).toContain("Signed as Ada");
    expect(screen.queryByRole("button", { name: /Sign with|Decline|Ask for/ })).toBeNull();
  });
  it.each([
    ["not-given", "No passkey was given, so nothing is signed. Try again, or decline."],
    ["failed", "The passkey could not be used, so nothing is signed. Try again, or decline."],
  ] as const)("that got no passkey says that nothing is signed: %s", async (fault, says) => {
    await signoff(SIGNOFF, (at) => (at.passkey.assert = async () => fault));
    await tap("Sign with your passkey");
    expect(screen.getByText(says).closest('[role="status"]')).toBeTruthy();
    expect(screen.getByRole<HTMLButtonElement>("button", { name: "Sign with your passkey" }).disabled).toBe(false);
  });
  it("that nobody confirmed is looked for", async () => {
    const { at } = await signoff();
    at.mac["/request"] = () => UNREACHED;
    await tap("Sign with your passkey");
    expect(screen.getByText("The Mac did not answer. Looking whether your answer arrived there.")).toBeTruthy();
    at.mac["/request"] = () => answered(SIGNOFF);
    await act(() => at.clock.pass(5000));
    expect(screen.getByText("The Mac did not answer, and knows of no answer of yours. Nothing is written. Try again.")).toBeTruthy();
  });
  it("gives way to the line for the Mac where it is not possible here, and Decline still works", async () => {
    const { unmount } = await signoff(PLAIN);
    expect(screen.queryByRole("button", { name: "Sign with your passkey" })).toBeNull();
    inOrder("Sign it at the Mac", "This page has no secure connection", "Decline works here. To sign, run this line at the Mac:", PLAIN.signing.line, "Copy the line", "Decline");
    await tap("Decline");
    expect(screen.getByRole("dialog", { name: "Decline this request?" })).toBeTruthy();
    unmount();
    await signoff(SIGNOFF, (at) => (at.passkey.can = () => false));
    expect(screen.getByText("This browser cannot ask for a passkey.")).toBeTruthy();
  });
});

describe("declining it", () => {
  it("takes a note, says what became of it, and moves the keyboard along", async () => {
    const { at, host } = await signoff(SIGNOFF, (one) => (one.mac["/decline"] = () => answered(DECLINED)));
    await tap("Decline");
    expect(sheet().getByText("Nothing is signed")).toBeTruthy();
    expect(sheet().getByText(/^The work stops there, and the agent reads what you write\./)).toBeTruthy();
    type(sheet().getByRole("textbox", { name: "Why, for the agent, if you like", description: "At most 280 letters." }), "Not this month.");
    await press(sheet().getByRole("button", { name: "Decline" }));
    expect(bodies(at, "/decline")).toEqual([{ request: SIGNOFF.id, note: "Not this month.", way: null }]);
    expect(screen.getByRole("dialog", { name: "Declined" })).toBeTruthy();
    expect(sheet().getByText("Nothing was written")).toBeTruthy();
    expect(sheet().getByText(/Not this month\./)).toBeTruthy();
    expect(screen.getByRole("dialog").contains(document.activeElement)).toBe(true);
    expect(document.activeElement?.textContent).toContain("The agent reads your note");
    await press(sheet().getByRole("button", { name: "Done" }));
    expect(host.navigation.go).toHaveBeenCalledWith("");
  });
  it("can be gone back from, and keeps what was typed, also over a reload", async () => {
    const { unmount } = await signoff();
    await tap("Decline");
    type(sheet().getByRole("textbox"), "Not this month.");
    await press(sheet().getByRole("button", { name: "Go back" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    unmount();
    await signoff();
    await tap("Decline");
    expect(sheet().getByRole<HTMLTextAreaElement>("textbox").value).toBe("Not this month.");
  });
  it("says a refusal where the button is, and forgets it with the sheet", async () => {
    const { at } = await signoff(SIGNOFF, (one) => (one.mac["/decline"] = () => refused("The Mac is busy.")));
    await tap("Decline");
    type(sheet().getByRole("textbox"), "Not this month.");
    await press(sheet().getByRole("button", { name: "Decline" }));
    expect(sheet().getByText("The Mac is busy.")).toBeTruthy();
    expect(sheet().getByRole<HTMLTextAreaElement>("textbox").value).toBe("Not this month.");
    await press(sheet().getByRole("button", { name: "Go back" }));
    expect(screen.queryByText("The Mac is busy.")).toBeNull();
    expect(at.busy.held()).toBe(true);
  });
});

describe("another way", () => {
  it("is asked for with what was typed, and its button gives way to a sentence that has the keyboard", async () => {
    const { at } = await signoff(SIGNOFF, (one) => (one.mac["/decline"] = () => answered(ASKED_INSTEAD)));
    const { inside, open } = wayOf(FILE.title);
    await open();
    type(inside.getByRole("textbox", { name: "Say more to the agent, if you like" }), "Only this one.");
    await press(inside.getByRole("button", { name: "Ask for this instead" }));
    expect(bodies(at, "/decline")).toEqual([{ request: SIGNOFF.id, note: "Only this one.", way: "file" }]);
    const said = inside.getByText("Asked for “Give this file a standing pass” instead. The agent will send you a new request.");
    expect(document.activeElement).toBe(said);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.queryByRole("button", { name: /Ask for this|Sign with|^Decline$/ })).toBeNull();
    const other = wayOf("Make the rule only warn");
    await other.open();
    expect(other.inside.getByText("This request is over, so nothing can be asked for here.")).toBeTruthy();
    expect(screen.queryByText("What each answer means")).toBeNull();
  });
  it("that nobody confirmed keeps its row open while it is looked for, and says so there", async () => {
    const { at } = await signoff();
    at.mac["/request"] = () => UNREACHED;
    const { row, inside, open } = wayOf(FILE.title);
    await open();
    await press(inside.getByRole("button", { name: "Ask for this instead" }));
    expect(inside.getByText("The Mac did not answer. Looking whether your answer arrived there.")).toBeTruthy();
    at.mac["/request"] = () => answered(ASKED_INSTEAD);
    await act(() => at.clock.pass(5000));
    expect([row.isConnected, row.open]).toEqual([true, true]);
    expect(document.activeElement?.textContent).toMatch(/^Asked for “Give this file a standing pass” instead\./);
  });
  it("says what the Mac says comes next: the fix brings no new request", async () => {
    const fixes = { ...ASKED_INSTEAD, said: { ...ASKED_INSTEAD.said!, says: ["The agent fixes it now."], way: "Fix the cause" } };
    await signoff(SIGNOFF, (at) => (at.mac["/decline"] = () => answered(fixes)));
    const { inside, open } = wayOf("Fix the cause");
    await open();
    await press(inside.getByRole("button", { name: "Ask for this instead" }));
    expect(inside.getByText("Asked for “Fix the cause” instead. The agent fixes it now.")).toBeTruthy();
  });
  it("needs no passkey, and says beside its own button what went wrong", async () => {
    const { at } = await signoff(PLAIN, (one) => (one.mac["/decline"] = () => refused("That way is not possible any more.", 400)));
    const { inside, open } = wayOf(FILE.title);
    await open();
    type(inside.getByRole("textbox"), "Only this one.");
    await press(inside.getByRole("button", { name: "Ask for this instead" }));
    expect(inside.getByText("That way is not possible any more.")).toBeTruthy();
    expect(screen.getAllByText("That way is not possible any more.")).toHaveLength(1);
    expect(inside.getByRole<HTMLTextAreaElement>("textbox").value).toBe("Only this one.");
    await act(() => at.clock.pass(5000));
    expect(inside.getByRole<HTMLTextAreaElement>("textbox").value).toBe("Only this one.");
  });
  it("cannot be tapped while an answer is on its way, and the way at the Mac has only its line", async () => {
    const slow = later<Signoff>();
    await signoff(SIGNOFF, (at) => (at.mac["/decline"] = slow.say));
    const { inside, open } = wayOf(FILE.title);
    await open();
    await press(inside.getByRole("button", { name: "Ask for this instead" }));
    expect(inside.getByRole<HTMLButtonElement>("button", { name: "Ask for this instead" }).disabled).toBe(true);
    const mac = wayOf("Pass every checkpoint, this once");
    await mac.open();
    expect(mac.inside.getAllByRole("button").map((one) => one.textContent)).toEqual(["Copy the line"]);
  });
});

describe("a request that ended or was answered elsewhere", () => {
  it("says so in the buttons' place, has the keyboard there, and offers nothing", async () => {
    const { at } = await signoff();
    await tap("Decline");
    type(sheet().getByRole("textbox"), "Not this month.");
    at.mac["/request"] = () => answered(ENDED);
    await act(() => at.clock.pass(5000));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.queryByRole("button")).toBeNull();
    inOrder("Nothing was signed", "The request ended", "Nobody answered it in time.", "You had written this, and it was not sent:", "Not this month.");
    expect(document.activeElement?.textContent).toContain("The request ended");
    expect([screen.queryByText("Other ways through"), screen.queryByText("What each answer means")]).toEqual([null, null]);
  });
  it("says so from the start where it is opened late", async () => {
    await signoff(ASKED_INSTEAD);
    inOrder("Nothing was written", "Declined", "Asked for instead", FILE.title);
    expect(screen.queryByRole("button")).toBeNull();
    expect(document.activeElement).toBe(document.body);
  });
});

describe("who can sign", () => {
  it("begins with what is asked, then the new one, then every signer's devices", async () => {
    await signers();
    inOrder(
      "Settings", "Who can sign", SIGNERS.says,
      "A new device wants to sign as Ada:", "Ada’s iPad, 3 minutes ago.", "If it is not yours, say no. Until you answer it cannot sign anything.",
      "Approve with my passkey", "It is not mine",
      "Ada", "Ada’s iPhone", "This device. Added on 2 December.", "A passkey", "Added on 9 December. Last signed 3 days ago.",
      "A passkey is kept by the device and opened with your face, your finger or its code. Only the devices named here can sign for you.",
      "Make a passkey on this device", "Technical details",
    );
    expect(screen.getByRole("link", { name: "Settings" }).getAttribute("href")).toBe("/settings");
    expect(screen.getByRole("button", { name: "Remove: Ada’s iPhone" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Remove: A passkey, added on 9 December" })).toBeTruthy();
  });
  it("approves with a passkey, says so, and keeps the keyboard there", async () => {
    const { at } = await signers(SIGNERS, (one) => (one.mac["/signers/approve"] = () => answered(APPROVED)));
    await tap("Approve with my passkey");
    expect(bodies(at, "/signers/approve")).toHaveLength(1);
    expect(screen.getByText("Ada’s iPad can sign now.")).toBeTruthy();
    expect(document.activeElement?.textContent).toContain("Ada’s iPad can sign now.");
    expect(screen.queryByRole("button", { name: "Approve with my passkey" })).toBeNull();
  });
  it("drops one that is not the user's, at once", async () => {
    const { at } = await signers(SIGNERS, (one) => (one.mac["/signers/refuse"] = () => answered(QUIET)));
    const assert = vi.spyOn(at.passkey, "assert");
    await tap("It is not mine");
    expect([bodies(at, "/signers/refuse"), assert.mock.calls]).toEqual([[{ pending: "p1" }], []]);
    expect(screen.getByText("It is gone, and it never signed anything.")).toBeTruthy();
  });
  it("says in the block itself what went wrong", async () => {
    const { at } = await signers(SIGNERS, (one) => (one.passkey.assert = async () => "not-given"));
    await tap("Approve with my passkey");
    expect(screen.getByText("No passkey was given, so it still cannot sign. Try again.")).toBeTruthy();
    at.passkey.assert = async () => "failed";
    await tap("Approve with my passkey");
    expect(screen.getByText("The passkey could not be used, so it still cannot sign. Try again.")).toBeTruthy();
    at.mac["/signers"] = () => UNREACHED;
    await tap("It is not mine");
    expect(screen.getByText("The Mac did not answer. Looking whether your answer arrived there.")).toBeTruthy();
    expect(screen.getByRole<HTMLButtonElement>("button", { name: "It is not mine" }).disabled).toBe(true);
  });
  it("says that nothing was sent where the Mac has not said yet how the list stands now", async () => {
    const base = aHost();
    const { mac, reader, sender, passkey, sent } = aMacWith(base);
    await reader.again(getSigningSigners).ask();
    const slow = later<Signers>();
    mac["/signers"] = slow.say;
    await showScreen(signing, "signers", { host: { ...base, installed: EVERYWHERE, reader, sender, passkey } });
    await tap("Approve with my passkey");
    const says = "The Mac has not said yet whether this passkey still waits, so nothing was sent. Try again in a moment.";
    const block = screen.getByRole("region", { name: "A new device wants to sign as Ada:" });
    expect(within(block).getByRole("status").textContent).toBe(says);
    expect(sent).toEqual([]);
    await act(async () => (slow.come(answered(SIGNERS)), settled()));
    expect(screen.queryByText(says)).toBeNull();
  });
  it("has the Mac's line for one this page cannot approve", async () => {
    await signers({ ...SIGNERS, waiting: [{ ...TABLET, ask: null, device: null }] });
    expect(text()).toContain("A new device wants to sign as Ada: it was made 3 minutes ago.");
    inOrder("It is approved at the Mac, with this line:", TABLET.line, "Copy the line", "It is not mine");
    expect(screen.queryByRole("button", { name: "Approve with my passkey" })).toBeNull();
  });
  it("cannot lose its last passkey, and says why", async () => {
    await signers({ ...QUIET, keys: [PHONE] });
    expect(screen.queryByRole("button", { name: /^Remove/ })).toBeNull();
    expect(screen.getByText("The last passkey cannot be removed here, because without one nothing could be signed.")).toBeTruthy();
  });
  it("says that the Mac did not answer, and why a device can make none", async () => {
    const { unmount } = await signers(QUIET, (at) => (at.mac["/signers"] = () => UNREACHED));
    expect(screen.getByRole("status").textContent).toBe("The Mac did not answer. Trying again.");
    unmount();
    const plain = await signers({ ...QUIET, here: { can: false, why_not: "This page has no secure connection.", has: false } });
    expect(screen.getByText("This page has no secure connection.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /^Make a passkey/ })).toBeNull();
    plain.unmount();
    await signers(QUIET, (at) => (at.passkey.can = () => false));
    expect(screen.getByText("This browser cannot ask for a passkey.")).toBeTruthy();
  });
});

describe("making a passkey here", () => {
  const FRESH: Signers = { ...QUIET, here: { can: true, why_not: null, has: false } };
  it("asks for a name, makes it in the tap, and says who has to approve it", async () => {
    const { at } = await signers(FRESH, (one) => (one.mac["/signers/add"] = () => answered(SIGNERS)));
    await tap("Make a passkey on this device");
    expect(screen.getByRole("dialog", { name: "Make a passkey" })).toBeTruthy();
    expect(sheet().getByText("This device cannot sign yet")).toBeTruthy();
    expect(sheet().getByText(/^With it you can sign from this device\. Nothing is made until you tap the button/)).toBeTruthy();
    const name = sheet().getByRole<HTMLInputElement>("textbox", { name: "Your name, as it stands on what you sign" });
    expect(name.value).toBe("Ada");
    await press(sheet().getByRole("button", { name: "Make a passkey" }));
    expect(bodies(at, "/signers/add")).toMatchObject([{ name: "Ada", challenge_id: "c1" }]);
    expect(screen.getByRole("dialog", { name: "Now approve it" })).toBeTruthy();
    const said = screen.getByRole("dialog").textContent!;
    expect(said).toContain("Ada’s iPad");
    expect(said).toContain("Open Oracle on a device that already signs as Ada and tap “Approve with my passkey”.");
    expect(said).toContain("No other device at hand? The Mac can approve it too.");
    expect(sheet().getByText((_, one) => one?.tagName === "CODE" && one.textContent === TABLET.line)).toBeTruthy();
    expect(said).toContain("If nobody approves it, it signs nothing.");
    expect(document.activeElement?.textContent).toContain("This device has its passkey.");
    await press(sheet().getByRole("button", { name: "Done" }));
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  it("waits for a name, keeps it over a reload, and says who signs already", async () => {
    const { unmount } = await signers({ ...QUIET, keys: [PHONE, { ...LAPTOP, name: "Eve" }] });
    await tap("Make a passkey on this device");
    expect(sheet().getByText("This device can sign already")).toBeTruthy();
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "Make a passkey" }).disabled).toBe(true);
    type(sheet().getByRole("textbox"), "Eve");
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "Make a passkey" }).disabled).toBe(false);
    unmount();
    await signers(FRESH);
    await tap("Make a passkey on this device");
    expect(sheet().getByRole<HTMLInputElement>("textbox").value).toBe("Eve");
    await press(sheet().getByRole("button", { name: "Go back" }));
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  it("has only the Mac to approve the very first one", async () => {
    const first = { ...TABLET, ask: null, device: null };
    await signers({ ...FRESH, keys: [] }, (at) => (at.mac["/signers/add"] = () => answered({ ...FRESH, keys: [], waiting: [first] })));
    await tap("Make a passkey on this device");
    type(sheet().getByRole("textbox"), "Ada");
    await press(sheet().getByRole("button", { name: "Make a passkey" }));
    expect(sheet().getByText("This device")).toBeTruthy();
    expect(sheet().getByText("No device signs as Ada yet, so the Mac approves it, with this line:")).toBeTruthy();
    expect(sheet().queryByText(/already signs as/)).toBeNull();
  });
  it.each([
    ["not-given", "No passkey was made. Try again, or go back."],
    ["failed", "This browser could not make a passkey. Try again, or go back."],
  ] as const)("says why there is none, and keeps the name: %s", async (fault, says) => {
    await signers(FRESH, (at) => (at.passkey.create = async () => fault));
    await tap("Make a passkey on this device");
    type(sheet().getByRole("textbox"), "Ada Lovelace");
    await press(sheet().getByRole("button", { name: "Make a passkey" }));
    expect(sheet().getByText(says)).toBeTruthy();
    expect(sheet().getByRole<HTMLInputElement>("textbox").value).toBe("Ada Lovelace");
  });
  it("says that it looks for it, or that the Mac knows of none", async () => {
    const { at } = await signers(FRESH);
    await tap("Make a passkey on this device");
    at.mac["/signers"] = () => UNREACHED;
    await press(sheet().getByRole("button", { name: "Make a passkey" }));
    expect(sheet().getByText("The Mac did not answer. Looking whether your passkey arrived there.")).toBeTruthy();
    at.mac["/signers"] = () => answered(FRESH);
    await act(() => at.clock.pass(5000));
    expect(sheet().getByText("The Mac did not answer, and knows of no new passkey. The one just made signs nothing. Make another.")).toBeTruthy();
  });
  it("says why it cannot be prepared", async () => {
    await signers(FRESH, (at) => (at.mac["/signers/begin"] = () => refused("Too many were begun. Wait a minute.")));
    await tap("Make a passkey on this device");
    expect(sheet().getByText("Too many were begun. Wait a minute.")).toBeTruthy();
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "One moment" }).disabled).toBe(true);
  });
});

describe("removing a passkey", () => {
  it("says what it means and who has to sign it, and is signed in one tap", async () => {
    const { at } = await signers(QUIET, (one) => (one.mac["/signers/removal/sign"] = () => answered(REMOVED)));
    await tap("Remove: A passkey, added on 9 December");
    expect(screen.getByRole("dialog", { name: "Remove this passkey?" })).toBeTruthy();
    expect(sheet().getByText("It can sign nothing any more, from the moment you sign this. What it signed before stays signed.")).toBeTruthy();
    expect(sheet().getByText(/^Another device of yours has to sign the removal: this one can\. The last passkey cannot be removed here/)).toBeTruthy();
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "One moment" }).disabled).toBe(true);
    await act(() => at.clock.pass(1000));
    await press(sheet().getByRole("button", { name: "Sign and remove" }));
    expect(screen.getByRole("dialog", { name: "It is removed" })).toBeTruthy();
    expect(document.activeElement?.textContent).toContain("It can sign nothing any more.");
    await press(sheet().getByRole("button", { name: "Done" }));
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  it("can be gone back from, and tells the Mac", async () => {
    const { at } = await signers(QUIET);
    await tap("Remove: Ada’s iPhone");
    expect(sheet().getByText(/^Another device of yours has to sign the removal\. Your browser asks for it\./)).toBeTruthy();
    await press(sheet().getByRole("button", { name: "Go back" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(bodies(at, "/signers/removal/stop")).toEqual([{ turn: "t1" }]);
  });
  it("says why not, and may be tried again", async () => {
    const { at } = await signers(QUIET, (one) => (one.mac["/signers/remove"] = () => refused("The Mac is busy.")));
    await tap("Remove: Ada’s iPhone");
    expect(sheet().getByText("The Mac is busy.")).toBeTruthy();
    at.mac["/signers/remove"] = () => answered(ASKS);
    await press(sheet().getByRole("button", { name: "Try again" }));
    at.passkey.assert = async () => "not-given";
    await press(sheet().getByRole("button", { name: "Sign and remove" }));
    expect(sheet().getByText("No passkey was given, so nothing is changed. Try again, or go back.")).toBeTruthy();
    at.mac["/signers/removal"] = () => answered({ ...ASKS, state: "not_done", ask: null, says: "It was not signed in time. Nothing is removed." });
    await act(() => at.clock.pass(1000));
    expect(sheet().getByText("It was not signed in time. Nothing is removed.")).toBeTruthy();
  });
  it("says that nothing was removed where nobody answered, or no passkey can be asked", async () => {
    const { unmount } = await signers(QUIET, (at) => (at.mac["/signers/remove"] = () => UNREACHED));
    await tap("Remove: Ada’s iPhone");
    expect(sheet().getByText("The Mac did not answer. Nothing is removed.")).toBeTruthy();
    unmount();
    const { at } = await signers(QUIET, (one) => (one.passkey.can = () => false));
    await tap("Remove: Ada’s iPhone");
    expect(sheet().getByText("This browser cannot ask for a passkey. Remove it from a device that signs, or at the Mac.")).toBeTruthy();
    expect(at.sent).toEqual([]);
    expect(sheet().getAllByRole("button").map((one) => one.textContent)).toEqual(["", "Go back"]);
  });
});
