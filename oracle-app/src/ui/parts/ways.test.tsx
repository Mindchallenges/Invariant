import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { type ComponentProps, useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import type { Follows as Said, Planned, Way, Ways as All } from "../../entities/contract/shared";
import type { ChangeState } from "../../use-cases/change";
import { HostProvider } from "../host";
import { WORDS, wordsOfNotSigned } from "../words";
import { Follows } from "./Follows";
import { Line } from "./Line";
import { PasskeyStep } from "./PasskeyStep";
import { Row } from "./Row";
import { Step } from "./Step";
import { Ways } from "./Ways";

const PERMANENT: Said = { permanent: true, says: "Permanent. Each change is asked about once.", adds: null };
const BACK: Said = { permanent: false, says: "It comes back. The rule reads the whole file.", adds: "So look twice." };

const way = (id: string, more: Partial<Way> = {}): Way => ({
  id,
  title: `Way ${id}`,
  when: `Right when ${id}.`,
  recommended: false,
  at_mac: false,
  does: `It does ${id}.`,
  follows: BACK,
  reach: "This file.",
  skips: "Everything there.",
  recorded: "In the house rules.",
  undo: "A later change takes it out.",
  good: "It says so openly.",
  cost: "It hides mistakes.",
  note: null,
  line: null,
  then: "This declines the request above.",
  ...more,
});
const FIX = way("fix", { title: "Fix the cause", when: "The agent fixes it. You sign nothing.", recommended: true, follows: null });
const FORCE = way("force", { title: "Pass every checkpoint, this once", at_mac: true, line: "invariant pipeline advance" });
const ALL: All = {
  open: [FIX, way("once", { follows: PERMANENT }), way("file", { note: "Other files are inspected again." }), way("warn"), way("retire"), FORCE],
  withheld: [{ title: "Give this line a standing pass", why: "This rule is about the whole change." }],
};

/** A feature around them, which keeps what is typed. */
const Kept = (props: Omit<ComponentProps<typeof Ways>, "more" | "onMore">) => {
  const [more, setMore] = useState<Readonly<Record<string, string>>>({});
  return <Ways {...props} more={more} onMore={({ id }, text) => setMore({ ...more, [id]: text })} />;
};
const draw = (more: Partial<ComponentProps<typeof Ways>> = {}) => {
  const onTake = vi.fn();
  const host = aHost();
  const drawn = (ways: All, over: Partial<ComponentProps<typeof Ways>> = {}) => (
    <HostProvider value={host}>
      <Kept title="Other ways through" ways={ways} button="Ask for this instead" onTake={onTake} {...more} {...over} />
    </HostProvider>
  );
  const { rerender } = render(drawn(ALL));
  return { onTake, host, again: (ways: All, over = {}) => rerender(drawn(ways, over)) };
};
const rowOf = (title: string) => screen.getByText(title).closest("details")!;
const fieldIn = (title: string) => within(rowOf(title)).getByRole<HTMLTextAreaElement>("textbox", { hidden: true });

afterEach(() => vi.unstubAllGlobals());

describe("what follows", () => {
  it("is framed where it is permanent, and is never folded", () => {
    const { container, rerender } = render(<Follows follows={PERMANENT} />);
    expect(container.textContent).toBe(PERMANENT.says);
    expect(container.querySelector("strong")?.textContent).toBe("Permanent.");
    expect(container.querySelector("details")).toBeNull();
    const framed = container.firstElementChild?.className;
    rerender(<Follows follows={BACK} />);
    expect(container.firstElementChild?.className).not.toBe(framed);
    expect(container.textContent).toBe("It comes back. The rule reads the whole file.So look twice.");
  });
});

describe("a row", () => {
  it("opens in place, with what is under its name and its mark in view before that", () => {
    render(<Row title="More about this choice" under="When it is right." mark="now">All of it</Row>);
    const row = rowOf("More about this choice");
    expect(row.open).toBe(false);
    expect(row.querySelector("summary")?.textContent).toBe("More about this choiceWhen it is right.now");
    fireEvent.click(row.querySelector("summary")!);
    expect(row.open).toBe(true);
    expect(within(row).getByText("All of it")).toBeTruthy();
  });
  it("needs neither", () => {
    render(<Row title="The exact lines you sign">They are</Row>);
    expect(rowOf("The exact lines you sign").querySelector("summary")?.textContent).toBe("The exact lines you sign");
  });
});

describe("the ways through", () => {
  it("are all there, closed, however many, with what is not possible last", () => {
    draw();
    const list = screen.getByRole("region", { name: "Other ways through" });
    const rows = [...list.querySelectorAll("details")];
    expect(rows.map((row) => [row.open, row.querySelector("summary")?.textContent])).toEqual([
      [false, "Fix the causeThe agent fixes it. You sign nothing.Recommended"],
      [false, "Way onceRight when once."],
      [false, "Way fileRight when file."],
      [false, "Way warnRight when warn."],
      [false, "Way retireRight when retire."],
      [false, "Pass every checkpoint, this onceRight when force.Only at the Mac"],
      [false, "Not possible hereWhat you might look for and will not find, and why."],
    ]);
    expect(rows.at(-1)?.textContent).toContain("This rule is about the whole change.");
  });
  it("say nothing of what is not possible where all is", () => {
    draw().again({ ...ALL, withheld: [] });
    expect(screen.queryByText("Not possible here")).toBeNull();
  });
  it("open to what a way does, what follows, and the rest in the boards' order", () => {
    draw();
    const inside = rowOf("Way file").lastElementChild!;
    const parts = [...inside.querySelectorAll("dt")].map((name) => [name.textContent, name.nextElementSibling?.textContent]);
    expect(parts).toEqual([
      ["How far it reaches", "This file."],
      ["What is not checked", "Everything there."],
      ["Where it is recorded", "In the house rules."],
      ["How it is undone", "A later change takes it out."],
      ["For", "It says so openly."],
      ["Against", "It hides mistakes."],
    ]);
    expect(inside.textContent).toMatch(/^It does file\.It comes back\..*Against.*Other files are inspected again\./s);
    expect(rowOf("Fix the cause").querySelector("strong")).toBeNull();
  });
  it("have what is typed kept by the feature, for one way alone, and are taken by a tap", () => {
    const { onTake } = draw({ example: "For example: the smaller half first." });
    expect(fieldIn("Way file").labels?.[0]?.textContent).toBe("Say more to the agent, if you like");
    expect(within(rowOf("Way file")).getByText("For example: the smaller half first.")).toBeTruthy();
    fireEvent.change(fieldIn("Way file"), { target: { value: " Only here. " } });
    expect(fieldIn("Way warn").value).toBe("");
    const button = within(rowOf("Way file")).getByRole("button", { name: "Ask for this instead", hidden: true });
    expect(button.nextElementSibling?.textContent).toBe("This declines the request above.");
    fireEvent.click(button);
    expect(onTake.mock.calls).toEqual([[ALL.open[2]]]);
    expect(fieldIn("Way file").value).toBe(" Only here. ");
  });
  it("say above the button of the one that was tapped how that went", () => {
    draw({ status: ({ id }) => (id === "file" ? "The Mac is busy." : null) });
    const row = within(rowOf("Way file"));
    expect(row.getByRole("status", { hidden: true }).textContent).toBe("The Mac is busy.");
    expect(within(rowOf("Way warn")).getByRole("status", { hidden: true }).textContent).toBe("");
  });
  it("keep what was typed when they are read again, while it is sent, and after a refusal", () => {
    const { again, host } = draw();
    fireEvent.change(fieldIn("Way file"), { target: { value: "Only here." } });
    expect(host.busy.held()).toBe(true);
    again({ ...ALL, open: ALL.open.slice(1).map((one) => ({ ...one })) });
    expect(fieldIn("Way file").value).toBe("Only here.");
    again(ALL, { waits: true });
    expect(within(rowOf("Way file")).getByRole<HTMLButtonElement>("button", { hidden: true }).disabled).toBe(true);
    again(ALL, { instead: ({ id }: Way) => (id === "file" ? <p>Asked for it.</p> : null) });
    expect(within(rowOf("Way file")).getByText("Asked for it.")).toBeTruthy();
    expect(within(rowOf("Way file")).queryByRole("button", { hidden: true })).toBeNull();
    expect(within(rowOf("Way warn")).getByRole("button", { hidden: true })).toBeTruthy();
    again(ALL);
    expect(fieldIn("Way file").value).toBe("Only here.");
  });
  it("have the line to copy in place of the button where one is only at the Mac", () => {
    draw({ instead: () => <p>Not from here.</p> });
    const row = within(rowOf("Pass every checkpoint, this once"));
    expect(row.getByText((_, one) => one?.tagName === "CODE" && one.textContent === "invariant pipeline advance")).toBeTruthy();
    expect(row.getAllByRole("button", { hidden: true }).map((one) => one.textContent)).toEqual(["Copy the line"]);
    expect([row.queryByRole("textbox", { hidden: true }), row.queryByText("Not from here.")]).toEqual([null, null]);
  });
});

describe("a step", () => {
  it("takes the keyboard where it takes the place of the one before it, and not when it is first drawn", () => {
    const drawn = (name: string) => (
      <Step name={name}>
        <button type="button">{name}</button>
      </Step>
    );
    const { rerender } = render(drawn("pick"));
    expect(document.activeElement).toBe(document.body);
    screen.getByRole("button").focus();
    rerender(drawn("pick"));
    expect(document.activeElement).toBe(screen.getByRole("button"));
    rerender(drawn("sign"));
    expect(document.activeElement).toBe(screen.getByRole("button").parentElement);
  });
});

describe("a line to copy", () => {
  const tap = () => act(async () => void fireEvent.click(screen.getByRole("button")));
  it("says when it was copied, and marks itself where a page has no clipboard", async () => {
    const writeText = vi.fn(async (_: string) => undefined);
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    render(<Line name="Pair a device" line="invariant oracle web pair" />);
    expect(screen.getByRole("button", { name: "Copy: Pair a device" })).toBeTruthy();
    await tap();
    expect(writeText).toHaveBeenCalledWith("invariant oracle web pair");
    expect(screen.getByRole("status").textContent).toBe("Copied.");
    vi.stubGlobal("navigator", {});
    await tap();
    expect(window.getSelection()?.toString()).toBe("invariant oracle web pair");
    expect(screen.getByRole("status").textContent).toBe("The line is marked. Copy it from there.");
  });
});

describe("the passkey step", () => {
  const run: Planned = {
    turn: "t",
    refused: null,
    where: "In Billing",
    was: "A new feature",
    becomes: "No steps at all",
    locked: true,
    says: null,
    warning: "Nothing checks the work before it lands.",
    steps: [],
    signing: null,
  };
  const asks = { turn: "t", state: "asks" as const, ask: null, says: "", holds: null, steps: [] };
  const Shown = ({ first, onSign, onBack }: { first: Partial<ChangeState>; onSign: () => void; onBack: () => void }) => {
    const [state] = useState({ run, change: asks, signing: "ready" as const, notSigned: null, unsure: false, ...first });
    return (
      <PasskeyStep state={state} onSign={onSign} onBack={onBack}>
        <p>Your signature is kept.</p>
      </PasskeyStep>
    );
  };
  const show = (first: Partial<ChangeState> = {}) => {
    const [onSign, onBack] = [vi.fn(), vi.fn()];
    return { onSign, onBack, ...render(<Shown first={first} onSign={onSign} onBack={onBack} />) };
  };
  it("shows both values and what can go wrong, and asks in the tap", () => {
    const { container, onSign, onBack } = show();
    expect(container.textContent).toContain("In BillingBefore: A new featureAfter: No steps at allYour signature is kept.");
    const button = screen.getByRole("button", { description: "Be careful. Nothing checks the work before it lands." });
    expect(button.textContent).toBe("Use my passkey");
    fireEvent.click(button);
    expect(onSign).toHaveBeenCalledOnce();
    fireEvent.click(screen.getByRole("button", { name: "Go back" }));
    expect(onBack).toHaveBeenCalledOnce();
  });
  it.each([
    ["the Mac has not said what for", { change: { ...asks, state: "working" as const } }],
    ["the passkey is being asked", { signing: "asking" as const }],
  ])("waits while %s", (_name, first) => {
    show({ ...first, run: { ...run, warning: null } });
    expect(screen.getByRole<HTMLButtonElement>("button", { name: "One moment" }).disabled).toBe(true);
    expect(screen.queryByText("Be careful.")).toBeNull();
  });
  it("says why it was not signed, and that it looks for an answer that did not come", () => {
    show({ signing: "not-signed", notSigned: { kind: "not-given" }, unsure: true });
    expect(screen.getByRole("status").textContent).toBe(`${WORDS.passkey.unsure}${wordsOfNotSigned({ kind: "not-given" })}`);
    expect(screen.getByRole("button", { name: "Use my passkey" })).toBeTruthy();
  });
  it("is nothing without a change", () => {
    expect(show({ run: null }).container.innerHTML).toBe("");
  });
  it("has a sentence for every reason", () => {
    expect(wordsOfNotSigned({ kind: "failed" })).toContain("could not be used");
    expect(wordsOfNotSigned({ kind: "unavailable" })).toBe(WORDS.passkey.none);
    expect(wordsOfNotSigned({ kind: "unreached" })).toBe(WORDS.passkey.unsure);
    expect(wordsOfNotSigned({ kind: "refused", says: "It is over.", status: 409 })).toBe("It is over.");
  });
  it("lets a feature that changes nothing say what is not done", () => {
    const own = { "not-given": "Nothing is signed." };
    expect(wordsOfNotSigned({ kind: "not-given" }, own)).toBe("Nothing is signed.");
    expect(wordsOfNotSigned({ kind: "failed" }, own)).toBe(wordsOfNotSigned({ kind: "failed" }));
    expect(wordsOfNotSigned({ kind: "refused", says: "It is over.", status: 409 }, own)).toBe("It is over.");
  });
});
