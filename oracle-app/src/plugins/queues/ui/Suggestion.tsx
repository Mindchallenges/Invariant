"use client";

import { type ReactNode, useState } from "react";
import { Act, Button, Sheet, useActions, useAfterAction } from "../../../sdk";
import { type Asks, besideFoot, footOf } from "../entities/acts";
import type { Action, Dismissing, PutOffFor, StopSheet, Suggestion as Suggested } from "../entities/contract";
import { Acts } from "./Acts";
import styles from "./Suggestions.module.css";
import { WORDS } from "./words";

const SAID = WORDS.suggestion;

interface TextProps {
  readonly sheet: StopSheet;
  readonly suggestion: Suggested;
  readonly onStop: (key: string) => void;
}

/** A suggestion, read whole (board 34): its text, who made it, who waits for it, and what else is so. */
export function SuggestionText({ sheet: { means, actions }, suggestion, onStop }: TextProps) {
  const { text, by, waiting, names } = suggestion;
  const beside = besideFoot(actions);
  return (
    <>
      <div className={styles.what}>
        <h3 className={styles.heading}>{SAID.text}</h3>
        {text
          .split("\n")
          .filter((line) => line.trim() !== "")
          .map((line, n) => (
            <p key={n} className={styles.line}>
              {line}
            </p>
          ))}
      </div>
      <p className={styles.dim}>{by}</p>
      {waiting !== null && (
        <div className={styles.others}>
          <p>{waiting}</p>
          <Names names={names} />
        </div>
      )}
      {means.length > 0 && <p className={styles.others}>{means.join(" ")}</p>}
      {beside.length > 0 && (
        <div className={styles.buttons}>
          <Acts actions={beside} hasMain={false} onStop={onStop} />
        </div>
      )}
    </>
  );
}

const Names = ({ names }: { names: readonly string[] }) => (
  <ul className={styles.titles}>
    {names.map((name, n) => (
      <li key={`${n} ${name}`} className={styles.title}>
        {name}
      </li>
    ))}
  </ul>
);

/** What each question is called on its button. */
const BUTTON: Record<Asks, string> = { later: SAID.putOff, dismissing: SAID.dismiss };

interface FootProps {
  readonly actions: readonly Action[];
  readonly suggestion: Suggested;
  /** Whose it is, over the question. */
  readonly over: ReactNode;
  readonly onStop: (key: string) => void;
}

/** What can be done with it, in view while its text scrolls, and what two of the buttons ask first. */
export function SuggestionFoot({ actions, suggestion: { later, dismissing }, over, onStop }: FootProps) {
  const [asked, setAsked] = useState<Asks | null>(null);
  // It is answered: what is asked next is asked about what the suggestion is then.
  useAfterAction(() => setAsked(null));
  const close = () => setAsked(null);
  const rows = footOf(actions, new Set<Asks>([...(later.length > 0 ? ["later" as const] : []), ...(dismissing !== null ? ["dismissing" as const] : [])]));
  return (
    <div className={styles.foot}>
      {rows.map((row, n) => (
        <div key={row.map((one) => (typeof one === "string" ? one : one.id)).join(" ")} className={styles.pair}>
          {row.map((one, at) =>
            typeof one === "string" ? (
              <Button key={one} main={n === 0 && at === 0} onClick={() => setAsked(one)}>
                {BUTTON[one]}
              </Button>
            ) : (
              <Act key={one.id} action={one} main={n === 0 && at === 0} onStop={onStop} />
            ),
          )}
        </div>
      ))}
      {asked === "later" && later.length > 0 && <Later later={later} onClose={close} />}
      {asked === "dismissing" && dismissing !== null && <Dismiss dismissing={dismissing} over={over} onStop={onStop} onClose={close} />}
    </div>
  );
}

/** Until when it is put off (board 35). */
function Later({ later, onClose }: { later: readonly PutOffFor[]; onClose: () => void }) {
  const actions = useActions();
  return (
    <Sheet over={SAID.stays} title={SAID.until} onClose={onClose}>
      <div className={styles.buttons}>
        {later.map(({ words, day, confirm }) => (
          <Button key={confirm} onClick={() => void actions.ask(confirm)}>
            <span>
              {words}
              {day !== null && <span className={styles.day}>, {day}</span>}
            </span>
          </Button>
        ))}
      </div>
      <p className={styles.dim}>{SAID.meanwhile}</p>
    </Sheet>
  );
}

interface DismissProps {
  readonly dismissing: Dismissing;
  readonly over: ReactNode;
  readonly onStop: (key: string) => void;
  readonly onClose: () => void;
}

/** What becomes of those that wait for it (board 36). */
function Dismiss({ dismissing: { says, names, all, one, then }, over, onStop, onClose }: DismissProps) {
  return (
    <Sheet over={over} title={SAID.others} onClose={onClose}>
      <div className={styles.others}>
        <p>{says}</p>
        <Names names={names} />
      </div>
      <div className={styles.buttons}>
        <Act action={all} main onStop={onStop} />
        <Act action={one} onStop={onStop} />
      </div>
      <p className={styles.dim}>{then}</p>
    </Sheet>
  );
}
