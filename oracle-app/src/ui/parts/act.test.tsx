import { act, fireEvent, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { answered } from "../../entities/answer";
import type { Action, Opens } from "../../entities/contract/shared";
import { HostProvider } from "../host";
import { Act, ActRow } from "./Act";
import { Back } from "./Back";
import { Mark } from "./Mark";
import { ScreenFrame, ScreenHead } from "./ScreenFrame";
import { Technical } from "./Technical";
import { useAfterAction, useFocusHeld, useFocusKept } from "../after";
import { useRef } from "react";

const within = (children: ReactNode, screens: readonly string[] = ["page", ""]) => {
  const host = { ...aHost(), installed: { screens, documentBlocks: [], projectSheets: [] } };
  const drawn = render(<HostProvider value={host}>{children}</HostProvider>);
  return { host, ask: vi.spyOn(host.actions, "ask").mockResolvedValue(), ...drawn };
};
const opening = (opens: Opens, words = "Open it"): Action => ({ id: "open", words, confirm: null, opens, note: null });
const asking = (note: string | null = null): Action => ({ id: "do", words: "Do it", confirm: "do:it", opens: null, note });
const button = (name: string | RegExp) => screen.getByRole("button", { name });

describe("one thing that may be done", () => {
  it("asks first where it does something", () => {
    const { ask } = within(<Act action={asking()} onStop={vi.fn()} />);
    fireEvent.click(button("Do it"));
    expect(ask.mock.calls).toEqual([["do:it"]]);
  });
  it("leads to a screen of the app, to today's page, or to a stop", () => {
    const onStop = vi.fn();
    const { host } = within(
      <>
        <Act action={opening({ kind: "screen", to: "page", query: { page: "a" } })} onStop={onStop} />
        <Act action={opening({ kind: "today", to: "conversation", query: { key: "a b" } }, "There")} onStop={onStop} />
        <Act action={opening({ kind: "stop", to: "k", query: {} }, "Stop")} onStop={onStop} />
      </>,
    );
    fireEvent.click(button("Open it"));
    expect(host.navigation.go).toHaveBeenCalledWith("page", { page: "a" });
    expect(screen.getByRole("link", { name: "There" }).getAttribute("href")).toBe("/old?open=conversation&key=a+b");
    fireEvent.click(button("Stop"));
    expect(onStop).toHaveBeenCalledWith("k");
  });
  it("is not there where this app has no screen for it, and may say so", () => {
    const gone = opening({ kind: "screen", to: "leftovers", query: {} });
    within(
      <>
        <Act action={gone} onStop={vi.fn()} />
        <Act action={gone} onStop={vi.fn()} otherwise="Look at it on the Mac." />
        <Act action={{ ...gone, opens: null }} onStop={vi.fn()} />
        <ul><ActRow title="Leftovers" says="What is left." action={gone} onStop={vi.fn()} /></ul>
      </>,
    );
    expect(screen.queryByRole("button")).toBeNull();
    expect(screen.getByText("Look at it on the Mac.")).toBeTruthy();
    expect(screen.queryByText("Leftovers")).toBeNull();
  });
  it("as a row is one button with its name and its line", () => {
    const { ask } = within(
      <ul>
        <ActRow title="Read its design" says="The page in the Library." action={opening({ kind: "today", to: "x", query: {} })} onStop={vi.fn()} />
        <ActRow title="Open in Terminal" says="Shows its conversation on the Mac's screen." action={asking()} onStop={vi.fn()} />
      </ul>,
    );
    expect(screen.getAllByRole("listitem")).toHaveLength(2);
    expect(screen.getByRole("link", { name: "Read its design The page in the Library." })).toBeTruthy();
    const row = button("Open in Terminal Shows its conversation on the Mac's screen.");
    fireEvent.click(row);
    expect(ask).toHaveBeenCalledWith("do:it");
  });
  it.each(["button", "row"])("wants a sentence first where the engine asks for one, as a %s", (kind) => {
    const action = asking("reason");
    const { ask } = within(kind === "row" ? <ul><ActRow title="It is done" says="Why?" action={action} onStop={vi.fn()} /></ul> : <Act action={action} onStop={vi.fn()} />);
    fireEvent.click(screen.getByRole("button"));
    const field = screen.getByRole<HTMLInputElement>("textbox", { name: "Why is it done?" });
    expect(document.activeElement).toBe(field);
    fireEvent.change(field, { target: { value: " It is in. " } });
    fireEvent.submit(field);
    expect(ask).toHaveBeenCalledWith("do:it", "It is in.");
  });
});

it("begins a screen that is opened from another with the way back, then whose it is and its title", () => {
  const { container } = within(
    <ScreenFrame back={{ screen: "", words: "All lines" }}>
      <ScreenHead over="Billing" title="Invoice export"><p>No calls for you here.</p></ScreenHead>
      <ScreenHead title="Who can sign" />
    </ScreenFrame>,
  );
  expect(container.textContent).toBe("All linesBillingInvoice exportNo calls for you here.Who can sign");
  expect(screen.getAllByRole("heading", { level: 2 }).map((one) => one.previousSibling?.textContent)).toEqual(["Billing", undefined]);
});

it("leads back to where a screen is opened from, where that is there", () => {
  const { unmount } = within(<Back screen="">All lines</Back>);
  expect(screen.getByRole("link", { name: "All lines" }).getAttribute("href")).toBe("/");
  unmount();
  const none = within(<Back screen="settings">Settings</Back>);
  expect(screen.queryByRole("link")).toBeNull();
  none.unmount();
  within(<Back screen="page" query={{ page: "a b" }}>Its page</Back>);
  expect(screen.getByRole("link", { name: "Its page" }).getAttribute("href")).toBe("/page?page=a+b");
});

it("draws a mark on its rail, and reads out nothing of it", () => {
  const { container } = render(<Mark mark="call" rails={["thick", "none"]} down />);
  expect([container.textContent, container.querySelector("span")?.getAttribute("aria-hidden")]).toEqual(["?", "true"]);
});

it("keeps two technical details of one name apart, and may have a name of its own", () => {
  const says = vi.spyOn(console, "error").mockImplementation(() => undefined);
  const details = [{ name: "Rule", value: "a" }, { name: "Rule", value: "b" }];
  render(<Technical title="Exact command and folder" details={details} />);
  expect(screen.getByText("Exact command and folder").tagName).toBe("SUMMARY");
  expect(screen.getAllByText("Rule")).toHaveLength(2);
  expect(says).not.toHaveBeenCalled();
  vi.restoreAllMocks();
});

it("has a button that copies the detail it is told is a line, and reads its value out once", async () => {
  const write = vi.fn(() => Promise.resolve());
  vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText: write } });
  const LINE = "invariant session close --task a-1";
  const draw = (line: string) => (
    <Technical title="Exact command and folder" copies="Command" details={[{ name: "Command", value: line }, { name: "Folder", value: "billing" }]} />
  );
  const { container, rerender } = render(draw(LINE));
  expect([...container.querySelectorAll("dd")].map((one) => one.querySelectorAll("button").length)).toEqual([1, 0]);
  expect(container.querySelector("dd code")?.textContent).toBe(LINE);
  expect(container.textContent?.split(LINE)).toHaveLength(2);
  await act(async () => void fireEvent.click(button("Copy: Command")));
  expect(write.mock.calls).toEqual([[LINE]]);
  expect(container.querySelector('[role="status"]')?.textContent).toBe("Copied.");
  // Of another line it is not said that it was copied.
  rerender(draw("invariant session land"));
  expect(container.querySelector('[role="status"]')?.textContent).toBe("");
  vi.unstubAllGlobals();
});

it("looks again when an action is over, and has the keyboard when its button went with it", async () => {
  const then = vi.fn();
  const Screen = ({ has }: { has: boolean }) => {
    const box = useRef<HTMLDivElement>(null);
    useAfterAction(then);
    useFocusKept(box);
    return <div ref={box} tabIndex={-1} data-testid="box">{has && <button>Pause</button>}</div>;
  };
  const job = { id: "j", state: "done", ok: true, over: null, headline: "Paused", line: "", why: null, output: "" };
  const host = aHost({ "GET /api/v1/job?id=j": answered(job) });
  const draw = (has: boolean) => <HostProvider value={host}><Screen has={has} /></HostProvider>;
  const { rerender } = render(draw(true));
  act(() => button("Pause").focus());
  await act(async () => host.actions.look("j"));
  expect(then).toHaveBeenCalledOnce();
  rerender(draw(false));
  act(() => host.actions.dismiss());
  expect(document.activeElement).toBe(screen.getByTestId("box"));
});

it("gives the keyboard to the box around a button that cannot be tapped any more, and leaves it where somebody took it", () => {
  const Held = ({ isDone }: { isDone: boolean }) => (
    <>
      <div {...useFocusHeld()} data-testid="box"><button type="button" disabled={isDone}>Send</button></div>
      <button type="button">Elsewhere</button>
    </>
  );
  const { rerender } = render(<Held isDone={false} />);
  button("Send").focus();
  rerender(<Held isDone />);
  // A browser takes the keyboard from it a frame later, and nothing is drawn after that.
  button("Send").blur();
  expect(document.activeElement).toBe(screen.getByTestId("box"));
  button("Elsewhere").focus();
  button("Elsewhere").blur();
  rerender(<Held isDone />);
  expect(document.activeElement).toBe(document.body);
});
