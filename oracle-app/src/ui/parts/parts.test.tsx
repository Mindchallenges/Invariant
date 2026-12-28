import { act, fireEvent, render, screen } from "@testing-library/react";
import { type ReactNode, createRef, useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { answered, failed } from "../../entities/answer";
import type { Confirm, Job } from "../../entities/contract/actions";
import { HostProvider, usePasskey, useSender } from "../host";
import { wordsOfFault, wordsOfStop } from "../words";
import { ActionSheet } from "./ActionSheet";
import { Ago } from "./Ago";
import { Box } from "./Box";
import { Button } from "./Button";
import { Choice, Choices } from "./Choice";
import { DocumentBlocks } from "./DocumentBlocks";
import { Field } from "./Field";
import { Heard } from "./Heard";
import { OpenProjectSheet, ProjectSheetButtons } from "./ProjectSheets";
import { ScreenLink } from "./ScreenLink";
import { Select } from "./Select";
import { Technical } from "./Technical";
import { Warning } from "./Warning";

const within = (host: ReturnType<typeof aHost>, children: ReactNode) =>
  render(<HostProvider value={host}>{children}</HostProvider>);

describe("a field", () => {
  const Typed = ({ most }: { most?: number }) => {
    const [value, setValue] = useState("");
    const more = most === undefined ? {} : { most };
    return <Field label="Your own words" hint="If you like." long value={value} onChange={setValue} {...more} />;
  };
  it("has a name and a hint, and keeps the app still while something is in it", () => {
    const host = aHost();
    within(host, <Typed />);
    const field = screen.getByRole("textbox", { name: "Your own words", description: "If you like." });
    expect(host.busy.held()).toBe(false);
    fireEvent.change(field, { target: { value: "Smaller." } });
    expect([(field as HTMLTextAreaElement).value, host.busy.held()]).toEqual(["Smaller.", true]);
    fireEvent.change(field, { target: { value: "" } });
    expect(host.busy.held()).toBe(false);
  });
  it("says how much room is left when it is nearly full", () => {
    within(aHost(), <Typed most={20} />);
    const field = screen.getByRole("textbox");
    fireEvent.change(field, { target: { value: "a".repeat(17) } });
    expect(screen.queryByRole("status")).toBeNull();
    fireEvent.change(field, { target: { value: "a".repeat(18) } });
    expect(screen.getByRole("status").textContent?.trim()).toBe("2 letters left");
    fireEvent.change(field, { target: { value: "a".repeat(19) } });
    expect(screen.getByRole("status").textContent?.trim()).toBe("1 letter left");
  });
  it("cuts nothing where all of it counts, and says how many letters are too many", () => {
    const Whole = () => {
      const [value, setValue] = useState("");
      return <Field whole long most={20} label="Your own words" value={value} onChange={setValue} />;
    };
    within(aHost(), <Whole />);
    const field = screen.getByRole("textbox") as HTMLTextAreaElement;
    expect(field.hasAttribute("maxlength")).toBe(false);
    fireEvent.change(field, { target: { value: "a".repeat(20) } });
    expect(screen.getByRole("status").textContent?.trim()).toBe("0 letters left");
    fireEvent.change(field, { target: { value: "a".repeat(21) } });
    expect(screen.getByRole("status").textContent?.trim()).toBe("1 letter too many");
    fireEvent.change(field, { target: { value: "a".repeat(32) } });
    expect([field.value.length, screen.getByRole("status").textContent?.trim()]).toEqual([32, "12 letters too many"]);
  });
  it("may be one line high", () => {
    within(aHost(), <Field label="Name" value="" onChange={() => undefined} />);
    expect(screen.getByRole("textbox").tagName).toBe("INPUT");
  });
  it("shows a phone's figures where it is for a number, and can be given the keyboard", () => {
    const ref = createRef<HTMLElement>();
    within(aHost(), <Field figures ref={ref} label="At most" value="6" onChange={() => undefined} />);
    const field = screen.getByRole("textbox");
    expect([field.getAttribute("inputmode"), field.getAttribute("type")]).toEqual(["numeric", "text"]);
    ref.current?.focus();
    expect(document.activeElement).toBe(field);
  });
  it("marks each place of the words that were refused, and names them for who cannot see it", () => {
    const Refused = ({ marks }: { marks: readonly string[] }) => (
      <Field label="Your own words" hint="If you like." long value="Ask Ada, and Ada alone." onChange={() => undefined} marks={marks} />
    );
    const { container, rerender } = within(aHost(), <Refused marks={["Ada"]} />);
    const field = screen.getByRole("textbox", { description: "If you like. Marked: “Ada”." });
    expect(field.getAttribute("aria-invalid")).toBe("true");
    const marked = [...container.querySelectorAll("mark")];
    expect(marked.map((one) => one.textContent)).toEqual(["Ada", "Ada"]);
    // Drawn behind what is typed, and never heard a second time.
    expect(marked[0]?.closest("[aria-hidden]")?.textContent?.replace("\u200b", "")).toBe("Ask Ada, and Ada alone.");
    rerender(<HostProvider value={aHost()}><Refused marks={[]} /></HostProvider>);
    expect(container.querySelector("mark")).toBeNull();
    expect(screen.getByRole("textbox", { description: "If you like." }).getAttribute("aria-invalid")).toBeNull();
  });
  it("marks nothing that was changed since", () => {
    const { container } = within(aHost(), <Field label="Words" long value="Ask Bo." onChange={() => undefined} marks={["Ada"]} />);
    expect(container.querySelector("mark")).toBeNull();
    expect(screen.getByRole("textbox").getAttribute("aria-invalid")).toBeNull();
  });
});

describe("choices", () => {
  const Asked = ({ many = false }: { many?: boolean }) => {
    const [picked, setPicked] = useState<readonly string[]>(["a"]);
    return (
      <Choices question="Which one?" many={many} picked={picked} onPick={setPicked}>
        <Choice value="a" title="The first" mark="now">
          It stays as it is.
        </Choice>
        <Choice value="b" title="The second" />
      </Choices>
    );
  };
  const checked = (role: string) => screen.getAllByRole<HTMLInputElement>(role).map((one) => one.checked);
  it("are rings in a group with the question's name, and one is picked", () => {
    render(<Asked />);
    expect(screen.getByRole("group", { name: "Which one?" })).toBeTruthy();
    fireEvent.click(screen.getByText("The second"));
    expect(checked("radio")).toEqual([false, true]);
  });
  it("are boxes where several may be taken", () => {
    render(<Asked many />);
    fireEvent.click(screen.getByText("The second"));
    expect(checked("checkbox")).toEqual([true, true]);
    fireEvent.click(screen.getByText("The first"));
    expect(checked("checkbox")).toEqual([false, true]);
  });
  it("are heard with what each leads to, and what stands inside one picks nothing", () => {
    const [onPick, onShow] = [vi.fn(), vi.fn()];
    const whole = <button onClick={onShow}>See it whole</button>;
    render(
      <Choices question="Which one?" hint="You may take more than one." many picked={[]} onPick={onPick}>
        <Choice value="a" title="The first" inside={whole}>
          It stays as it is.
        </Choice>
      </Choices>,
    );
    expect(screen.getByText("You may take more than one.")).toBeTruthy();
    expect(screen.getByRole("checkbox", { name: "The first", description: "It stays as it is." })).toBeTruthy();
    fireEvent.click(screen.getByText("See it whole"));
    expect([onShow.mock.calls.length, onPick.mock.calls.length]).toEqual([1, 0]);
  });
  it("are cards, or rows where they are short", () => {
    const { rerender } = render(<Choices question="Which one?" picked={[]} onPick={vi.fn()}>none</Choices>);
    const cards = screen.getByRole("group").className;
    rerender(<Choices rows question="Which one?" picked={[]} onPick={vi.fn()}>none</Choices>);
    expect(screen.getByRole("group").className).not.toBe(cards);
  });
  it("stand in their group", () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    expect(() => render(<Choice value="a" title="A" />)).toThrow("stands in its group");
    vi.restoreAllMocks();
  });
});

it("has one box by itself, with a word at its right", () => {
  const onChange = vi.fn();
  render(<Box on={false} onChange={onChange} mark="now">No limit</Box>);
  fireEvent.click(screen.getByRole("checkbox", { name: /^No limit/ }));
  expect(onChange).toHaveBeenCalledWith(true);
});

it("has the device's own list for one of many short words", () => {
  const onChange = vi.fn();
  render(
    <Select label="From" value="8" onChange={onChange}>
      <option value="8">8</option>
      <option value="9">9</option>
    </Select>,
  );
  fireEvent.change(screen.getByRole("combobox", { name: "From" }), { target: { value: "9" } });
  expect(onChange).toHaveBeenCalledWith("9");
});

it("reads out what is not drawn, as it changes where it is live", () => {
  render(<><Heard>one</Heard><Heard live>two</Heard></>);
  expect([screen.getByText("one").getAttribute("role"), screen.getByRole("status").textContent]).toEqual([null, "two"]);
});

describe("a link to a screen", () => {
  const show = (onTap?: (event: { preventDefault(): void }) => void) =>
    render(<ScreenLink screen="page" query={{ project: "a b" }} current {...(onTap ? { onTap } : {})}>Open</ScreenLink>);
  it("is a real one, with what it is to show", () => {
    show();
    const link = screen.getByRole("link", { current: "page" });
    expect(link.getAttribute("href")).toMatch(/^\/page\/?\?project=a\+b$/);
  });
  it("tells of a plain tap, which may be kept here, and leaves every other to the browser", () => {
    const onTap = vi.fn((event: { preventDefault(): void }) => event.preventDefault());
    show(onTap);
    const link = screen.getByRole("link");
    expect(fireEvent.click(link)).toBe(false);
    link.addEventListener("click", (event) => event.preventDefault());
    for (const key of ["metaKey", "ctrlKey", "shiftKey", "altKey"]) fireEvent.click(link, { [key]: true });
    expect(onTap).toHaveBeenCalledOnce();
  });
});

it("draws what others put beside a document, with the document", () => {
  const View = ({ project, page }: { project: string; page: string }) => <p>{`${project}, ${page}`}</p>;
  const documentBlocks = ["notes", "marks"].map((id) => ({ id, View }));
  within({ ...aHost(), installed: { screens: [], documentBlocks, projectSheets: [] } }, <DocumentBlocks project="billing" page="bill" />);
  expect(screen.getAllByText("billing, bill")).toHaveLength(2);
});

describe("what others open on a project's screen", () => {
  const View = ({ project, onClose }: { project: string; onClose: () => void }) => <button onClick={onClose}>{`Close ${project}`}</button>;
  const projectSheets = [{ id: "talk", words: "New conversation", View }, { id: "tracks", words: "Parallel tracks", View }];
  const among = (sheets: typeof projectSheets) => ({ ...aHost(), installed: { screens: [], documentBlocks: [], projectSheets: sheets } });

  it("has a button each, in their order, and says which was tapped", () => {
    const onOpen = vi.fn();
    within(among(projectSheets), <ProjectSheetButtons onOpen={onOpen} />);
    expect(screen.getAllByRole("button").map(({ textContent }) => textContent)).toEqual(["New conversation", "Parallel tracks"]);
    fireEvent.click(screen.getByText("Parallel tracks"));
    expect(onOpen.mock.calls).toEqual([["tracks"]]);
  });

  it("has no button in an app that was built without them", () => {
    const { container } = within(among([]), <ProjectSheetButtons onOpen={vi.fn()} />);
    expect(container.innerHTML).toBe("");
  });

  it("is one sheet, told whose screen it lies over, and nothing where no feature has it", () => {
    const onClose = vi.fn();
    within(among(projectSheets), <OpenProjectSheet id="talk" project="billing" onClose={onClose} />);
    fireEvent.click(screen.getByText("Close billing"));
    expect(onClose).toHaveBeenCalledOnce();
    // An address somebody kept may name one that was left out.
    expect(within(among([]), <OpenProjectSheet id="talk" project="billing" onClose={onClose} />).container.innerHTML).toBe("");
  });
});

it("says how long ago, and keeps it true", async () => {
  const host = aHost();
  within(host, <Ago since={host.clock.now() / 1000 - 90} />);
  expect(screen.getByText("1 minute ago").getAttribute("datetime")).toMatch(/^1970-/);
  await act(() => host.clock.pass(60_000));
  expect(screen.getByText("2 minutes ago")).toBeTruthy();
});

it("warns by a sign, by words and by a frame, and is heard with its button", () => {
  const { container } = render(
    <>
      <Warning id="warns" says="No test runs any more." />
      <Button main aria-describedby="warns">
        Sign and save
      </Button>
    </>,
  );
  const button = screen.getByRole("button", { description: "Be careful. No test runs any more." });
  expect(button.textContent).toBe("Sign and save");
  expect(container.querySelector("svg")?.getAttribute("aria-hidden")).toBe("true");
});

it("keeps what is technical folded, and shows nothing where there is nothing", () => {
  const { rerender, container } = render(<Technical details={[]} />);
  expect(container.innerHTML).toBe("");
  rerender(<Technical details={[{ name: "Folder", value: "billing" }]} />);
  expect(container.querySelector("details")?.open).toBe(false);
  expect(screen.getByText("billing").tagName).toBe("DD");
});

describe("the sheet of an action", () => {
  const confirm: Confirm = {
    key: "k",
    title: "Close the window?",
    sentence: "Its session stays unfinished.",
    place: "In Billing",
    ends: ["One window"],
    run: "Close it",
    refused: null,
    nonce: "n",
    expires: null,
    technical: [{ name: "Folder", value: "billing" }],
  };
  const job: Job = { id: "j", state: "running", ok: null, headline: "Closing", line: "It takes a moment.", why: null, output: "", over: "Billing, Invoice export" };
  const start = async (answers: Parameters<typeof aHost>[0]) => {
    const host = aHost(answers);
    within(host, <ActionSheet />);
    expect(screen.queryByRole("dialog")).toBeNull();
    await act(() => host.actions.ask("k"));
    return host;
  };
  const tap = async (name: string) => act(async () => void fireEvent.click(screen.getByRole("button", { name })));

  it("says what it would do, does it, and says how it went", async () => {
    const answers = {
      "GET /api/v1/confirm?key=k": answered(confirm),
      "POST /api/v1/act": answered(job),
      "GET /api/v1/job?id=j": answered({ ...job, state: "done", ok: false, headline: "Not closed", why: "It works.", output: "all of it" }),
    };
    const host = await start(answers);
    expect(screen.getByRole("dialog", { name: "Close the window?" }).textContent).toContain("One window");
    await tap("Close it");
    expect(screen.getByRole("dialog", { name: "Closing" }).textContent).toContain("it goes on by itself");
    await act(() => host.clock.pass(1000));
    expect(screen.getByRole("dialog", { name: "Not closed" }).textContent).toContain("It works.");
    expect(screen.getByRole("heading", { name: "Not closed" }).previousSibling?.textContent).toBe("Billing, Invoice export");
    expect(screen.getByText("all of it").tagName).toBe("PRE");
    expect(screen.getByText("Show the full output").tagName).toBe("SUMMARY");
    await tap("Done");
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  it("says what the Mac could not write down of one that worked too", async () => {
    await start({
      "GET /api/v1/confirm?key=k": answered(confirm),
      "POST /api/v1/act": answered({ ...job, state: "done", ok: true, headline: "Closed", why: "The Mac could not write down how this ended." }),
    });
    await tap("Close it");
    expect(screen.getByRole("dialog", { name: "Closed" }).textContent).toContain("The Mac could not write down how this ended.");
    expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
  });
  it("says where it is done, that nothing happens by itself, and can be gone back from", async () => {
    const host = await start({ "GET /api/v1/confirm?key=k": answered(confirm) });
    const dialog = screen.getByRole("dialog");
    expect(screen.getByRole("heading", { name: "Close the window?" }).previousSibling?.textContent).toBe("In Billing");
    expect(screen.getByText("Exact command and folder").closest("details")?.open).toBe(false);
    expect(dialog.textContent).toContain("Nothing happens unless you confirm it.");
    expect(screen.getByText("Its session stays unfinished.")).toBeTruthy();
    expect(screen.getByText("It closes or deletes:").nextSibling?.textContent).toBe("One window");
    expect([...dialog.querySelectorAll("button")].map((one) => one.textContent)).toEqual(["", "Close it", "Go back"]);
    await tap("Go back");
    expect([screen.queryByRole("dialog"), host.sent]).toEqual([null, []]);
  });
  it("copies the exact command, which runs nothing", async () => {
    const write = vi.fn(() => Promise.resolve());
    vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText: write } });
    const LINE = "invariant session close --task a-1";
    const host = await start({
      "GET /api/v1/confirm?key=k": answered({ ...confirm, technical: [{ name: "Command", value: LINE }, ...confirm.technical] }),
    });
    const exact = screen.getByText("Exact command and folder").closest("details")!;
    expect([...exact.querySelectorAll("dd")].map((one) => one.textContent)).toEqual([`${LINE}Copy: Command`, "billing"]);
    await act(async () => void fireEvent.click(screen.getByRole("button", { name: "Copy: Command" })));
    expect(write.mock.calls).toEqual([[LINE]]);
    expect(screen.getByText("Copied.")).toBeTruthy();
    expect([host.actions.state().step, host.sent]).toEqual(["asked", []]);
    vi.unstubAllGlobals();
  });
  it("counts down how long it can be confirmed, and then only looks again", async () => {
    const host = await start({ "GET /api/v1/confirm?key=k": answered({ ...confirm, expires: 1000 + 120 }) });
    expect(screen.getByText(/It can be confirmed for 2 minutes\./)).toBeTruthy();
    await act(() => host.clock.pass(95_000));
    expect(screen.getByText(/It can be confirmed for less than a minute\./)).toBeTruthy();
    await act(() => host.clock.pass(30_000));
    expect(screen.getByText("It can no longer be confirmed.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Close it" })).toBeNull();
    await tap("Look again");
    expect(host.actions.state().step).toBe("asked");
  });
  it("can try again what did not work, as the main button, and only while it knows what was asked", async () => {
    const failed = { ...job, state: "done", ok: false, headline: "The tests did not start", line: "Nothing was changed.", why: "The folder is in use." };
    const answers = { "GET /api/v1/confirm?key=k": answered(confirm), "POST /api/v1/act": answered(failed), "GET /api/v1/job?id=j": answered(failed) };
    const host = await start(answers);
    await tap("Close it");
    const names = () => [...screen.getByRole("dialog").querySelectorAll("button")].map((one) => one.textContent);
    expect(names()).toEqual(["", "Try again", "Done"]);
    await tap("Try again");
    expect(screen.getByRole("dialog", { name: "Close the window?" })).toBeTruthy();
    await act(async () => host.actions.look("j"));
    expect(names()).toEqual(["", "Done"]);
  });
  it("has no button for what may not run, but one that looks again", async () => {
    const refused = { ...confirm, place: "", ends: [], technical: [], run: null, nonce: null, refused: "It moved." };
    const answers: Record<string, ReturnType<typeof answered>> = { "GET /api/v1/confirm?key=k": answered(refused) };
    await start(answers);
    expect(screen.getByText("It moved.")).toBeTruthy();
    answers["GET /api/v1/confirm?key=k"] = answered(confirm);
    await tap("Look again");
    expect(screen.getByRole("button", { name: "Close it" })).toBeTruthy();
  });
  it("does not offer to look again at a yes nobody answered", async () => {
    await start({ "GET /api/v1/confirm?key=k": answered(confirm) });
    await tap("Close it");
    expect(screen.getByRole("dialog", { name: "It is not known how it ended" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Look again" })).toBeNull();
    await tap("Done");
  });
  it("says where the record of one is that the Mac has forgotten, and only of such a one", async () => {
    const host = await start({ "GET /api/v1/confirm?key=k": answered(confirm), "GET /api/v1/job?id=j": failed({ kind: "refused", says: "x", status: 404 }) });
    await act(async () => host.actions.look("j"));
    expect(screen.getByRole("dialog", { name: "It is not known how it ended" })).toBeTruthy();
    expect(screen.getByText("web/actions.log, in Oracle’s own folder").tagName).toBe("DD");
    await tap("Done");
    await act(() => host.actions.ask("k"));
    await tap("Close it");
    expect(screen.queryByText(/actions\.log/)).toBeNull();
  });
  it("offers it where the question was not answered", async () => {
    await start({ "GET /api/v1/confirm?key=k": failed({ kind: "refused", says: "Nobody knows it.", status: 404 }) });
    expect(screen.getByText("Nobody knows it.")).toBeTruthy();
    await tap("Look again");
    expect(screen.getByRole("dialog")).toBeTruthy();
    await tap("Close");
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});

it("has a sentence for every end of an action and every drawing that is none", () => {
  const stops = [
    { kind: "gone" as const },
    { kind: "unsure" as const },
    { kind: "unreached" as const },
    { kind: "unpaired" as const },
    { kind: "too-long" as const },
    { kind: "refused" as const, says: "No.", status: 409 },
  ].map((why) => wordsOfStop({ step: "stopped", why }));
  const faults = (["long", "unreadable", "slow"] as const).map(wordsOfFault);
  expect(new Set([...stops, ...faults]).size).toBe(9);
});

it("lends the sender and the passkey by hooks of their own", () => {
  const host = aHost();
  const seen: unknown[] = [];
  const Asks = () => (seen.push(useSender(), usePasskey()), null);
  within(host, <Asks />);
  expect(seen).toEqual([host.sender, host.passkey]);
});
