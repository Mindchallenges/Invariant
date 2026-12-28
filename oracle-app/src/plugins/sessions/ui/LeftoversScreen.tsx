"use client";

import { type ReactNode, useLayoutEffect, useRef, useState } from "react";
import {
  Part,
  ScreenFrame,
  ScreenHead,
  ScreenLink,
  Technical,
  tintOf,
  useFocusHeld,
  useFocusKept,
  useHasScreen,
  wordsOfProblem,
} from "../../../sdk";
import type { LeftConversation, LeftFolder, LeftTask, Leftovers } from "../entities/contract";
import { Do } from "./Doing";
import styles from "./LeftoversScreen.module.css";
import { useLeftBehind } from "./desk";
import { WORDS } from "./words";

const SAID = WORDS.leftovers;

/** What stayed behind: tasks nothing else leads to, and what outlived its task (board 25, ruling 47). */
export function LeftoversScreen() {
  const { data, problem } = useLeftBehind();
  const box = useRef<HTMLElement>(null);
  useFocusKept(box);
  return (
    <ScreenFrame ref={box} back={{ screen: "", words: WORDS.allLines }}>
      <ScreenHead title={SAID.title}>
        {data === null ? (
          // That nobody answers is the header's to say; it is asked again by itself.
          <p role="status">{problem === null || problem.kind === "unreached" ? SAID.reading : wordsOfProblem(problem)}</p>
        ) : (
          <>
            <p>{data.says}</p>
            {data.unread !== null && <p>{data.unread}</p>}
          </>
        )}
      </ScreenHead>
      {data !== null && <Whole left={data} />}
    </ScreenFrame>
  );
}

function Whole({ left }: { left: Leftovers }) {
  const { closed, landed, conversations, folders, shown, how, technical } = left;
  // A row goes with what was done to it, also a moment after the sheet that did it.
  const held = useFocusHeld();
  return (
    <div {...held} className={styles.whole}>
      <Rows title={SAID.closed(closed.length)} shown={shown} more={left.more_closed}>
        {closed.map((one) => ({ key: one.key, row: <Left one={one} /> }))}
      </Rows>
      <Rows title={SAID.landed(landed.length)} shown={shown} more={left.more_landed}>
        {landed.map((one) => ({ key: one.key, row: <Left one={one} /> }))}
      </Rows>
      <Rows title={SAID.conversations(conversations.length)} shown={shown} more={left.more_conversations}>
        {conversations.map((one) => ({ key: one.key, row: <Left one={one} last={one.last} /> }))}
      </Rows>
      <Rows title={SAID.folders(folders.length)} shown={shown} more={left.more_folders}>
        {folders.map((one) => ({ key: one.key, row: <Folder one={one} /> }))}
      </Rows>
      {how !== null && <p className={styles.dim}>{how}</p>}
      <Technical details={technical} />
    </div>
  );
}

interface RowsProps {
  readonly title: string;
  /** How many are in view before the rest is opened. */
  readonly shown: number;
  /** What the row says that has the rest behind it; null where there is none. */
  readonly more: string | null;
  readonly children: readonly { readonly key: string; readonly row: ReactNode }[];
}

/** One list. Its rest opens in place, and the keyboard goes on with the first row of it. */
function Rows({ title, shown, more, children }: RowsProps) {
  const [isOpen, setOpen] = useState(false);
  const next = useRef<HTMLLIElement>(null);
  useLayoutEffect(() => {
    if (isOpen) next.current?.focus();
  }, [isOpen]);
  if (children.length === 0) return null;
  return (
    <Part title={title}>
      <ul className={styles.rows}>
        {(isOpen ? children : children.slice(0, shown)).map(({ key, row }, at) => (
          <li key={key} className={styles.row} {...(at === shown ? { ref: next, tabIndex: -1 } : {})}>
            {row}
          </li>
        ))}
        {!isOpen && more !== null && (
          <li className={styles.rest}>
            <button type="button" className={styles.more} onClick={() => setOpen(true)}>
              {more}
            </button>
          </li>
        )}
      </ul>
    </Part>
  );
}

interface LeftProps {
  readonly one: LeftTask | LeftConversation;
  /** What its agent said last. */
  readonly last?: string | null;
}

/** A task or a conversation. Its name opens it where there is something to open, and this app has the screen for it. */
function Left({ one: { title, name, tint, says, opens, action }, last = null }: LeftProps) {
  const hasScreen = useHasScreen(opens?.to ?? "");
  const called = <Called title={title} name={name} tint={tint} />;
  return (
    <>
      <p className={styles.title}>
        {opens !== null && hasScreen ? (
          <ScreenLink screen={opens.to} query={opens.query} className={styles.link}>
            {called}
          </ScreenLink>
        ) : (
          called
        )}
      </p>
      <p className={styles.dim}>{says}</p>
      {last !== null && <p className={styles.dim}>{last}</p>}
      {action !== null && (
        <div className={styles.act}>
          <Do action={action} />
        </div>
      )}
    </>
  );
}

const Folder = ({ one: { title, name, tint, says } }: { one: LeftFolder }) => (
  <>
    <p className={styles.title}>
      <Called title={title} name={name} tint={tint} />
    </p>
    <p className={styles.dim}>{says}</p>
  </>
);

/** The Mac's words, whose last are the project's name: that one wears its colour. */
const Called = ({ title, name, tint }: Pick<LeftFolder, "title" | "name" | "tint">) => (
  <>
    {title.slice(0, title.length - name.length)}
    <span className={tintOf(tint)}>{name}</span>
  </>
);
