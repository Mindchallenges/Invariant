import { act, fireEvent, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import { settled } from "../../../tests/hand-clock";
import { answered, failed } from "../../sdk";
import questions from ".";
import type { Question } from "./entities/contract";
import { aHearing, aQuestion, anAnswer } from "./tests/a-question";

const AT = "/api/v1/questions/q1";

beforeEach(() => {
  sessionStorage.clear();
  vi.stubGlobal("requestAnimationFrame", (then: () => void) => (then(), 0));
  return () => vi.unstubAllGlobals();
});

type Says = Record<string, ReturnType<typeof answered> | ReturnType<typeof failed>>;

/** The screen at an address, over a Mac that says what the test wrote down. */
async function open(question: Question | null = aQuestion(), says: Says = {}, query: Record<string, string> = { id: "q1" }, installed: readonly string[] = ["page"]) {
  if (question !== null) says[`GET ${AT}`] ??= answered(question);
  const host = { ...aHost(says), installed: { screens: installed, documentBlocks: [], projectSheets: [] } };
  const drawn = await showScreen(questions, "question", { query, host });
  return { ...drawn, says, later: (ms = 5000) => act(() => host.clock.pass(ms)) };
}
/** As a browser has it: what is behind an open sheet cannot be reached. */
const reachable = () => within([...document.querySelectorAll<HTMLElement>("dialog[open]")].at(-1) ?? document.body);
const button = (name: string | RegExp) => reachable().getByRole<HTMLButtonElement>("button", { name });
const tap = (name: string | RegExp) => act(async () => (fireEvent.click(button(name)), await settled()));
const type = (label: string, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
const words = () => screen.getByLabelText<HTMLTextAreaElement>("Your own words, if you like");

describe("a question, whole", () => {
  it("has a screen of its own on the lines' tab", () => {
    expect([questions.tabs, questions.screens.map(({ path, tab }) => [path, tab])]).toEqual([[], [["question", ""]]]);
  });
  it("says who asks, what stands still, what it is about and why now, before the choices", async () => {
    const { container } = await open();
    const text = container.textContent ?? "";
    const order = ["Billing asks, 10 minutes ago", "How should the finished", "Nothing else starts in Billing", "What this is about", "Why now", "Your choice", "Attached", "Your own words", "Send my answer", "Technical details"];
    expect(order.map((one) => text.indexOf(one))).toEqual(order.map((one) => text.indexOf(one)).sort((a, b) => a - b));
    expect(order.every((one) => text.includes(one))).toBe(true);
  });
  it("names each choice, what it leads to, which is recommended and which needs a sign-off", async () => {
    await open();
    const [small, large] = screen.getAllByRole<HTMLInputElement>("radio");
    expect(screen.getByRole("group", { name: "Your choice" })).toBeTruthy();
    expect(small).toBe(screen.getByRole("radio", { name: "Smaller", description: /The agent recommends this: You look for what comes/ }));
    expect(large).toBe(screen.getByRole("radio", { name: "As large as the others", description: /sign-off afterwards/ }));
    expect([small?.checked, large?.checked]).toEqual([false, false]);
  });
  it("can be sent once something is picked, and one choice takes the other's place", async () => {
    await open();
    expect(button("Send my answer").disabled).toBe(true);
    fireEvent.click(screen.getByLabelText("Smaller"));
    fireEvent.click(screen.getByLabelText("As large as the others"));
    expect(screen.getAllByRole<HTMLInputElement>("radio").map((one) => one.checked)).toEqual([false, true]);
    expect(button("Send my answer").disabled).toBe(false);
    await tap("Take no choice");
    expect(button("Send my answer").disabled).toBe(true);
  });
  it("takes several where the agent allows it", async () => {
    await open(aQuestion({ many: true }));
    for (const box of screen.getAllByRole("checkbox")) fireEvent.click(box);
    expect(screen.getAllByRole<HTMLInputElement>("checkbox").every((one) => one.checked)).toBe(true);
    fireEvent.click(screen.getByLabelText("Smaller"));
    expect(screen.getAllByRole<HTMLInputElement>("checkbox").map((one) => one.checked)).toEqual([false, true]);
  });
  it("shows the proposed answer where only the user can word it, and puts it behind typed words", async () => {
    await open(aQuestion({ choices: [], open: { helps: "A name.", example: "Line map", answer: "Timeline", why: "It is short." } }));
    expect(screen.queryByRole("radio")).toBeNull();
    type("Your answer", "Mine.");
    await tap("Use these words");
    expect(screen.getByLabelText<HTMLTextAreaElement>("Your answer").value).toBe("Mine.\nTimeline");
    expect(document.activeElement).toBe(screen.getByLabelText("Your answer"));
  });
  it("is read again at once when somebody is back at the page", async () => {
    const { host, says } = await open();
    says[`GET ${AT}`] = answered(aQuestion({ asks: "Nothing stands still." }));
    await act(async () => (host.returned(), await settled()));
    expect(screen.getByText("Nothing stands still.")).toBeTruthy();
  });
  it("says its place among several, and leads to the next one", async () => {
    const { host } = await open(aQuestion({ place: "1 of 3", following: "q2" }));
    expect(screen.getByText("Question 1 of 3")).toBeTruthy();
    await tap("Look at the next one");
    expect(host.navigation.go).toHaveBeenCalledWith("question", { id: "q2" });
  });
  it("says what its writer left out", async () => {
    await open(aQuestion({ lacks: ["What this is about is missing or not whole."], about: "" }));
    expect(screen.getByRole("heading", { name: "Not complete" })).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "What this is about" })).toBeNull();
  });
  it("says when it is gone, and when the Mac is silent", async () => {
    await open(null, { [`GET ${AT}`]: failed({ kind: "refused", says: "This question is not here any more.", status: 404 }) });
    expect(screen.getByText("This question is not here any more.")).toBeTruthy();
    expect(button("Back to the lines")).toBeTruthy();
  });
  it("says that nothing was sent where it stands there from before and the Mac has not said it since, and keeps what was picked", async () => {
    const { host, says, unmount } = await open();
    unmount();
    let come: (answer: ReturnType<typeof answered>) => void = () => undefined;
    says[`GET ${AT}`] = new Promise((then) => (come = then)) as never;
    await showScreen(questions, "question", { query: { id: "q1" }, host });
    fireEvent.click(screen.getByLabelText("Smaller"));
    await tap("Send my answer");
    expect(screen.getByText(/has not said yet how this question stands now, so nothing was sent/)).toBeTruthy();
    expect(host.sent).toEqual([]);
    await act(async () => (come(answered(aQuestion())), await settled()));
    expect(screen.queryByText(/has not said yet/)).toBeNull();
    expect(screen.getByLabelText<HTMLInputElement>("Smaller").checked).toBe(true);
  });
  it("leads to the lines where the address names none, and Back does not come here again", async () => {
    const { host } = await open(null, {}, {});
    expect(host.navigation.instead.mock.calls).toEqual([[""]]);
    expect(host.navigation.go).not.toHaveBeenCalled();
    expect(screen.getByText("Opening the lines.")).toBeTruthy();
  });
});

describe("what is attached", () => {
  it("opens a picture over the whole screen, and another beside it", async () => {
    await open();
    await tap("Open: All of one size");
    const dialog = screen.getByRole("dialog", { name: "All of one size" });
    expect(within(dialog).getAllByRole("img")).toHaveLength(1);
    fireEvent.change(within(dialog).getByLabelText("Beside it"), { target: { value: `${AT}/files/small` } });
    expect(within(dialog).getAllByRole("img").map((one) => one.getAttribute("src"))).toEqual([`${AT}/files/large`, `${AT}/files/small`]);
    await tap("At its real size");
    expect(button("Fit it in")).toBeTruthy();
    fireEvent.error(within(dialog).getAllByRole("img")[0] as HTMLElement);
    expect(within(dialog).getByText("This picture cannot be shown now.")).toBeTruthy();
    await tap("Close");
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  it("opens the picture of a choice without picking it", async () => {
    await open();
    await tap("See it whole: Finished tasks drawn smaller");
    expect(screen.getByRole("dialog", { name: "Finished tasks drawn smaller" })).toBeTruthy();
    expect(screen.getAllByRole<HTMLInputElement>("radio").some((one) => one.checked)).toBe(false);
    await tap("Close");
  });
  it("shows a text as it was written, and a page with its place in the Library", async () => {
    const page = answered(new Blob(["The colours"]));
    const { host } = await open(aQuestion(), { [`GET ${AT}/files/notes`]: answered(new Blob(["<b>not bold</b>"])), [`GET ${AT}/files/kept`]: page });
    await tap("Open: What was tried");
    await act(async () => void (await vi.waitFor(() => screen.getByText("<b>not bold</b>"))));
    expect(screen.queryByRole("button", { name: "Open it in the Library" })).toBeNull();
    await tap("Close");
    await tap("Open: The colours");
    await tap("Open it in the Library");
    expect(host.navigation.go).toHaveBeenCalledWith("page", { project: "/work/billing", page: "architecture/panel", place: "Tokens" });
  });
  it("offers no Library where the app has none", async () => {
    await open(aQuestion(), {}, { id: "q1" }, []);
    await tap("Open: The colours");
    expect(screen.getByText("This is how the page was when the agent asked.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Open it in the Library" })).toBeNull();
  });
  it("says so where a text cannot be read", async () => {
    await open();
    await tap("Open: What was tried");
    await act(async () => void (await vi.waitFor(() => screen.getByText("This text cannot be read now."))));
  });
});

describe("sending", () => {
  const given = aQuestion({ state: "answered", answer: anAnswer({ words: "In grey." }), asks: "No calls for you here any more.", turn: "t2" });
  it("says it is written down only when it was, once, and holds the page still until then", async () => {
    const { host, says, later } = await open();
    expect(host.busy.held()).toBe(false);
    fireEvent.click(screen.getByLabelText("Smaller"));
    type("Your own words, if you like", "In grey.");
    expect(host.busy.held()).toBe(true);
    says[`POST ${AT}/answer`] = answered(given);
    fireEvent.click(button("Send my answer"));
    fireEvent.click(button("Send my answer"));
    expect(screen.getByText("Sending your answer.")).toBeTruthy();
    await act(settled);
    expect(host.sent).toHaveLength(1);
    const sheet = screen.getByRole("dialog", { name: "Your answer is written down" });
    expect(sheet.textContent).toContain("SmallerIn grey.Kept. The agent reads it");
    expect(host.busy.held()).toBe(false);
    says[`GET ${AT}`] = answered({ ...given, state: "read", answer: anAnswer({ words: "In grey.", got: "The agent has it and goes on." }) });
    await later();
    expect(within(sheet).getByText("The agent has it and goes on.")).toBeTruthy();
    await tap("Done");
    expect(host.navigation.go).toHaveBeenCalledWith("");
  });
  it("can be changed within the minute, from what was said", async () => {
    await open(aQuestion(), { [`POST ${AT}/answer`]: answered(given) });
    type("Your own words, if you like", "In grey.");
    await tap("Send my answer");
    await tap("Change it, within one minute");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(words().value).toBe("In grey.");
    expect(document.activeElement).toBe(screen.getByRole("group", { name: "Your answer to the question" }));
    await tap("Leave my answer as it was");
    expect(screen.getByRole("heading", { name: "Answered in Oracle" })).toBeTruthy();
  });
  it("leads to the next of several", async () => {
    const { host } = await open(aQuestion(), { [`POST ${AT}/answer`]: answered({ ...given, following: "q2" }) });
    type("Your own words, if you like", "In grey.");
    await tap("Send my answer");
    await tap("The next question");
    expect(host.navigation.go).toHaveBeenCalledWith("question", { id: "q2" });
  });
  it("keeps every word where it was refused, and says why", async () => {
    const { says } = await open();
    type("Your own words, if you like", "In grey.");
    says[`POST ${AT}/answer`] = failed({ kind: "refused", says: "This question has changed since you looked at it.", status: 409 });
    await tap("Send my answer");
    expect(screen.getByText("This question has changed since you looked at it.")).toBeTruthy();
    expect(words().value).toBe("In grey.");
    says[`POST ${AT}/answer`] = failed({ kind: "too-long" });
    await tap("Send my answer");
    expect(screen.getByText(/too long to send/)).toBeTruthy();
  });
  it("is there again after the page was loaded anew", async () => {
    const first = await open();
    type("Your own words, if you like", "In grey.");
    fireEvent.click(screen.getByLabelText("Smaller"));
    first.unmount();
    await open();
    expect([words().value, screen.getByLabelText<HTMLInputElement>("Smaller").checked]).toEqual(["In grey.", true]);
  });
  it("says where it was answered first, and keeps what was not sent", async () => {
    const { says, later } = await open();
    type("Your own words, if you like", "In grey.");
    says[`GET ${AT}`] = answered({ ...given, answer: anAnswer({ where: "Answered at the Mac", words: "the small ones", until: null }) });
    await later();
    expect(document.activeElement).toBe(screen.getByRole("heading", { name: "Answered at the Mac" }));
    expect(screen.getByText("the small ones")).toBeTruthy();
    expect(screen.getByText("Your words were not sent.")).toBeTruthy();
    expect(words().value).toBe("In grey.");
    expect(screen.queryByRole("button", { name: /Send|Change/ })).toBeNull();
    await tap("Clear them");
    expect(screen.queryByText("Your words were not sent.")).toBeNull();
  });
  it("says which choice was not sent, where nothing was typed", async () => {
    const { says, later } = await open();
    fireEvent.click(screen.getByLabelText("Smaller"));
    says[`GET ${AT}`] = answered({ ...given, answer: anAnswer({ choices: [2], until: null }) });
    await later();
    expect(screen.getByText("What you had picked was not sent.").nextSibling?.textContent).toBe("Smaller");
    expect(screen.queryByLabelText("Your own words, if you like")).toBeNull();
  });
  it("can be changed from the screen too, and leads on to the next", async () => {
    const { host } = await open({ ...given, following: "q2" });
    await tap("The next question");
    expect(host.navigation.go).toHaveBeenCalledWith("question", { id: "q2" });
    await tap("Back to the lines");
    expect(host.navigation.go).toHaveBeenCalledWith("");
    await tap("Change it, within one minute");
    expect(words().value).toBe("In grey.");
  });
  it("says why the agent took it back", async () => {
    await open(aQuestion({ state: "taken_back", taken_back: "The answer was in the design." }));
    expect(screen.getByRole("heading", { name: "The agent took the question back" })).toBeTruthy();
    expect(screen.getByText("The answer was in the design.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Send my answer" })).toBeNull();
  });
});

describe("asking back", () => {
  it("keeps the question open, and the reply comes by itself and is read out", async () => {
    const { says, later, host } = await open();
    fireEvent.click(screen.getByLabelText("Smaller"));
    await tap("Ask back");
    const sheet = screen.getByRole("dialog", { name: "Ask back" });
    await tap("I cannot decide from this");
    const field = within(sheet).getByLabelText<HTMLTextAreaElement>("What do you want to know?");
    expect([field.value, document.activeElement]).toEqual(["I cannot decide from this. ", field]);
    const asked = { by: "you" as const, words: "I cannot decide from this.", at: 1 };
    says[`POST ${AT}/ask-back`] = answered(aQuestion({ talk: [asked], turn: "t2" }));
    await tap("Ask");
    expect(within(sheet).getByText(/^The agent has your question/)).toBeTruthy();
    says[`GET ${AT}`] = answered(aQuestion({ talk: [asked, { by: "agent", words: "More fit. You decide.", at: 2 }], turn: "t2" }));
    await later();
    expect(within(sheet).getByText("More fit. You decide.")).toBeTruthy();
    expect(screen.getByText("The agent replied.").getAttribute("role")).toBe("status");
    await tap("Back to my choice");
    expect(screen.getByRole("heading", { name: "You asked back" })).toBeTruthy();
    expect(screen.getByLabelText<HTMLInputElement>("Smaller").checked).toBe(true);
    expect(host.sent).toHaveLength(1);
  });
  it("keeps what was typed where it was not sent, and when the sheet is closed", async () => {
    await open(aQuestion({ talk: [{ by: "agent", words: "So.", at: 1 }] }));
    await tap("Ask back");
    type("Ask something else", "Why?");
    await tap("Ask");
    expect(screen.getByText(/your question is not there/)).toBeTruthy();
    await tap("Close");
    await tap("Ask back");
    expect(screen.getByLabelText<HTMLTextAreaElement>("Ask something else").value).toBe("Why?");
  });
});

describe("later", () => {
  it("says each time with its hour, that nobody decides, and leads back to the lines", async () => {
    const { host, says } = await open();
    await tap("Later");
    expect(screen.getByRole("dialog", { name: "Remind me" }).textContent).toContain(
      "Nobody decides for you in the meantime. Nothing else starts in Billing until you answer.",
    );
    await tap("In one hour, at 11:00");
    expect(host.navigation.go).not.toHaveBeenCalled();
    expect(screen.getByText(/nothing was changed/)).toBeTruthy();
    says[`POST ${AT}/later`] = answered(aQuestion({ state: "put_off", put_off: "You asked to be reminded at 11:00.", turn: "t2" }));
    await tap("In one hour, at 11:00");
    expect(host.navigation.go).toHaveBeenCalledWith("");
  });
  it("can be taken back", async () => {
    await open(aQuestion({ state: "put_off", put_off: "You asked to be reminded at 11:00." }), {
      [`POST ${AT}/later`]: answered(aQuestion({ turn: "t2" })),
    });
    expect(screen.getByText("You asked to be reminded at 11:00.")).toBeTruthy();
    await tap("Later");
    await tap("Put it back on top now");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.queryByText("You asked to be reminded at 11:00.")).toBeNull();
  });
});

describe("a photo or a drawing", () => {
  const pen: object = new Proxy({}, { get: (_all, name) => (name === "measureText" ? () => ({ width: 10 }) : () => undefined), set: () => true });
  beforeEach(() => {
    vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(pen as never);
    vi.spyOn(HTMLCanvasElement.prototype, "toBlob").mockImplementation((done, kind) => done(new Blob(["x"], { type: kind ?? "image/png" })));
    vi.spyOn(HTMLCanvasElement.prototype, "getBoundingClientRect").mockReturnValue({ left: 0, top: 0, width: 100, height: 100 } as DOMRect);
    HTMLCanvasElement.prototype.setPointerCapture = () => undefined;
    vi.stubGlobal("createImageBitmap", vi.fn(async () => ({ width: 300, height: 200, close: () => undefined })));
    return () => vi.restoreAllMocks();
  });
  const paper = () => screen.getByRole("application");
  const PICTURES: Says = { [`GET ${AT}/files/small`]: answered(new Blob(["s"])), [`GET ${AT}/files/large`]: answered(new Blob(["l"])) };
  const drawSheet = async (question = aQuestion(), more: Says = {}) => {
    const says = { ...PICTURES, ...more };
    const all = await open(question, says);
    await tap("Photo or drawing");
    await act(async () => void (await vi.waitFor(() => paper())));
    return all;
  };
  const stroke = () => {
    fireEvent.pointerDown(paper(), { isPrimary: true, button: 0, clientX: 10, clientY: 10 });
    fireEvent.pointerMove(paper(), { isPrimary: true, clientX: 60, clientY: 60 });
    fireEvent.pointerUp(paper(), { isPrimary: true });
    fireEvent.pointerMove(paper(), { isPrimary: true, clientX: 90, clientY: 90 });
  };

  it("draws on the picture of the choice, writes on it, takes the last away, and goes with the answer", async () => {
    const kept = answered({ file: "f1", type: "jpeg", width: 300, height: 200 });
    const { host } = await drawSheet(aQuestion(), { [`POST ${AT}/files?over=small`]: kept });
    expect(paper().getAttribute("aria-label")).toContain("Finished tasks drawn smaller. Your drawing on it: 0 lines");
    expect(button("Add to my answer").disabled).toBe(true);
    stroke();
    expect(paper().getAttribute("aria-label")).toContain("1 line.");
    await tap("Text");
    expect(button("Text").getAttribute("aria-pressed")).toBe("true");
    type("Words on the picture", "bigger");
    await tap("Put them there");
    expect(paper().getAttribute("aria-label")).toContain("Your words on it: bigger.");
    fireEvent.keyDown(paper(), { key: "ArrowUp" });
    fireEvent.keyDown(paper(), { key: "a" });
    stroke();
    expect(paper().getAttribute("aria-label")).toContain("1 line.");
    await tap("Undo");
    expect(paper().getAttribute("aria-label")).not.toContain("bigger");
    expect(host.busy.held()).toBe(true);
    await tap("Add to my answer");
    await act(async () => void (await vi.waitFor(() => expect(screen.queryByRole("dialog")).toBeNull())));
    expect(screen.getByText("Your drawing")).toBeTruthy();
    expect(button("Send my answer").disabled).toBe(false);
    await tap("Take it away");
    expect(screen.queryByText("Your drawing")).toBeNull();
  });
  it("keeps the drawing when the sheet is closed or the picture was not sent", async () => {
    await drawSheet();
    stroke();
    await tap("Add to my answer");
    await act(async () => void (await vi.waitFor(() => screen.getByText(/the picture was not sent/))));
    await tap("Close");
    await tap("Photo or drawing");
    expect(paper().getAttribute("aria-label")).toContain("1 line.");
    fireEvent.change(screen.getByLabelText("Picture"), { target: { value: "large" } });
    await act(async () => void (await vi.waitFor(() => expect(paper().getAttribute("aria-label")).toContain("All of one size"))));
  });
  it("takes a photo where the agent sent no picture", async () => {
    await open(aQuestion({ attached: [] }), { [`POST ${AT}/files`]: answered({ file: "f2", type: "jpeg", width: 3, height: 2 }) });
    await tap("Photo or drawing");
    expect(screen.queryByRole("application")).toBeNull();
    const field = document.querySelector<HTMLInputElement>('input[type="file"]');
    expect(field?.accept).toBe("image/jpeg,image/png");
    const pressed = vi.spyOn(field as HTMLInputElement, "click").mockImplementation(() => undefined);
    await tap("Take a photo");
    expect(pressed).toHaveBeenCalled();
    fireEvent.change(field as HTMLInputElement, { target: { files: [new File(["x"], "a.jpg")] } });
    await act(async () => void (await vi.waitFor(() => paper())));
    expect(screen.getByText("On your photo")).toBeTruthy();
    await tap("Add to my answer");
    await act(async () => void (await vi.waitFor(() => screen.getByText("Your photo"))));
  });
});

describe("answering by speaking", () => {
  class Recorder extends EventTarget {
    static last: Recorder | null = null;
    state = "inactive";
    mimeType = "audio/mp4";
    start() {
      this.state = "recording";
      Recorder.last = this;
    }
    stop() {
      this.state = "inactive";
      this.dispatchEvent(Object.assign(new Event("dataavailable"), { data: new Blob(["x"]) }));
      this.dispatchEvent(new Event("stop"));
    }
  }
  const micro = (getUserMedia: () => Promise<unknown>) => {
    vi.stubGlobal("MediaRecorder", Recorder);
    vi.stubGlobal("OfflineAudioContext", class {
      decodeAudioData = async () => ({ numberOfChannels: 1, getChannelData: () => new Float32Array(10) });
    });
    Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia }, configurable: true });
  };
  const stream = { getTracks: () => [Object.assign(new EventTarget(), { stop: vi.fn() })] };
  const until = (look: () => unknown) => act(async () => void (await vi.waitFor(look)));

  it("records, says what it understood, and sends it after a tap", async () => {
    micro(async () => stream);
    const { host } = await open(aQuestion(), {
      [`POST ${AT}/speech?of=answer`]: answered(aHearing()),
      [`POST ${AT}/answer`]: answered(aQuestion({ state: "answered", answer: anAnswer({ where: "Answered by speaking", words: "but in grey." }) })),
    });
    type("Your own words, if you like", "Typed.");
    await tap("Speak");
    const sheet = screen.getByRole("dialog", { name: "Answer by speaking" });
    expect(sheet.textContent).toContain("1: Smaller.");
    expect(sheet.textContent).toContain("2: As large as the others. It will ask for your sign-off afterwards.");
    expect(within(sheet).getByText(/no voice of its own/)).toBeTruthy();
    await tap("Say my answer");
    await until(() => screen.getByText(/^Listening\. Say your answer/));
    await tap("I am done");
    await until(() => screen.getByRole("dialog", { name: "What I understood" }));
    expect(screen.getByText("Smaller. But in grey.").tagName).toBe("STRONG");
    expect(screen.getByText(/What you typed is not sent with it/)).toBeTruthy();
    expect(host.sent.filter((one) => one.address.endsWith("/answer"))).toEqual([]);
    await tap("Yes, that is my answer");
    expect(host.sent.at(-1)?.body).toMatchObject({ spoken: "h1", choices: [1], words: "but in grey." });
    expect(screen.getByRole("dialog", { name: "Your answer is written down" })).toBeTruthy();
  });
  it("reads aloud after the first tap, leads the keyboard on, and hears the yes", async () => {
    micro(async () => stream);
    class Utterance extends EventTarget {
      constructor(readonly text: string) {
        super();
      }
    }
    const said: Utterance[] = [];
    const voices = [{ name: "Samantha", lang: "en-US", localService: true, default: true }];
    vi.stubGlobal("SpeechSynthesisUtterance", Utterance);
    vi.stubGlobal("speechSynthesis", { getVoices: () => voices, speak: (one: Utterance) => said.push(one), cancel: () => undefined });
    const over = () => act(async () => (said.at(-1)?.dispatchEvent(new Event("end")), await settled()));
    await open(aQuestion(), {
      [`POST ${AT}/speech?of=answer`]: answered(aHearing()),
      [`POST ${AT}/speech?of=yes`]: answered(aHearing({ yes: true })),
      [`POST ${AT}/answer`]: answered(aQuestion({ state: "answered", answer: anAnswer({ files: ["f"] }) })),
    });
    await tap("Speak");
    expect(said).toEqual([]);
    await tap("Listen");
    expect(said.map((one) => one.text)).toEqual([
      "How should the finished tasks be drawn?",
      "1: Smaller.",
      "2: As large as the others. It will ask for your sign-off afterwards.",
      "The agent recommends: Smaller. You look for what comes, not for what is done.",
    ]);
    expect(document.activeElement).toBe(button("Stop reading"));
    await tap("Stop reading");
    await tap("Say my answer");
    await until(() => expect(document.activeElement).toBe(button("I am done")));
    await tap("I am done");
    await until(() => screen.getByText("Reading it back to you."));
    expect(document.activeElement?.textContent).toContain("I would write down:");
    expect(said.at(-1)?.text).toBe("Smaller. But in grey.");
    await over();
    await until(() => screen.getByText("Listening for your yes."));
    await tap("Say yes");
    await until(() => screen.getByText("Listening for your yes."));
    await act(async () => void Recorder.last?.stop());
    await tap("Say it again");
    await until(() => button("I am done"));
    await tap("I am done");
    await until(() => screen.getByText("Reading it back to you."));
    await over();
    await until(() => screen.getByText("Listening for your yes."));
    await tap("Yes, that is my answer");
    expect(screen.getAllByAltText("Goes with your answer").length).toBeGreaterThan(0);
  });
  it("opens the sheet of its notice once, and not again when the answer is changed", async () => {
    await open(aQuestion({ state: "answered", answer: anAnswer() }), {}, { id: "q1", speak: "1" });
    await tap("Change it, within one minute");
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  it("puts what was heard into the field to be corrected", async () => {
    micro(async () => stream);
    await open(aQuestion(), { [`POST ${AT}/speech?of=answer`]: answered(aHearing()) }, { id: "q1", speak: "1" });
    await tap("Say my answer");
    await until(() => button("I am done"));
    await tap("I am done");
    await until(() => button("Correct it by typing"));
    await tap("Correct it by typing");
    expect([words().value, screen.getByLabelText<HTMLInputElement>("Smaller").checked]).toEqual(["but in grey.", true]);
    expect(document.activeElement).toBe(words());
  });
  it("says why there is no microphone, and where it would work", async () => {
    micro(async () => { throw new DOMException("no", "NotAllowedError"); });
    vi.stubGlobal("matchMedia", () => ({ matches: true }));
    await open();
    await tap("Speak");
    await tap("Say my answer");
    await until(() => screen.getByText(/The microphone is not allowed for this page/));
    Object.defineProperty(navigator, "mediaDevices", { value: undefined, configurable: true });
    await tap("Say my answer");
    await until(() => screen.getByText(/^Speaking works in Safari on this device: http/));
    await tap("Type my answer");
    expect(document.activeElement).toBe(words());
  });
  it("says so where nothing is installed on the Mac", async () => {
    const why_not = "Speaking is not installed on this Mac. You can type your answer.";
    await open(aQuestion({ speaking: { can: false, why_not, language: "en" } }));
    await tap("Speak");
    expect(screen.getByText(why_not)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Say my answer" })).toBeNull();
    expect(button("Type my answer")).toBeTruthy();
  });
});
