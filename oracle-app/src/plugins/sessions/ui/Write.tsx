"use client";

import { type KeyboardEvent, useId, useLayoutEffect, useRef } from "react";
import { Heard, TapRow } from "../../../sdk";
import type { Command } from "../entities/contract";
import { isGoing } from "../entities/mine";
import { matching } from "../entities/slash";
import { Sign } from "./Sign";
import type { FootProps } from "./Foot";
import styles from "./Write.module.css";
import { WORDS } from "./words";

/** The most letters of a message, as the Mac takes it, and from how few on it is said how many are left. */
const [MOST, FEW] = [8000, 400];

/** The field with its arrow, and the square while the agent works. */
export function Write({ now, state, talking, isMain }: FootProps & { isMain: boolean }) {
  const { may, commands } = now;
  const { draft, doing } = state;
  const field = useRef<HTMLTextAreaElement>(null);
  const about = useId();
  // As high as what is in it; the style sheet says where that ends.
  useLayoutEffect(() => {
    const { current } = field;
    if (current === null) return;
    current.style.height = "auto";
    current.style.height = `${current.scrollHeight + current.offsetHeight - current.clientHeight}px`;
  }, [draft]);
  const left = MOST - draft.length;
  const onKey = (event: KeyboardEvent) => {
    if (event.key !== "Enter" || !(event.metaKey || event.ctrlKey)) return;
    event.preventDefault();
    void talking.send();
  };
  return (
    <>
      <Commands
        draft={draft}
        commands={commands}
        onTake={(command) => {
          talking.write(command);
          field.current?.focus();
        }}
      />
      <form
        className={styles.write}
        onSubmit={(event) => {
          event.preventDefault();
          void talking.send();
        }}
      >
        <textarea
          ref={field}
          rows={1}
          className={styles.field}
          aria-label={WORDS.message}
          aria-describedby={about}
          placeholder={may.hint}
          maxLength={MOST}
          dir="auto"
          value={draft}
          readOnly={doing === "message"}
          onKeyDown={onKey}
          onChange={(event) => talking.write(event.target.value)}
        />
        <Stop now={now} state={state} talking={talking} />
        <Sign name={WORDS.send} main={isMain} submit disabled={draft.trim() === "" || doing !== null}>
          <path d="M8 13.5v-11M3.5 7 8 2.5 12.5 7" />
        </Sign>
      </form>
      <p id={about} role="status" className={styles.about}>
        {left <= FEW && WORDS.left(left)}
      </p>
    </>
  );
}

/** Stops what the agent does now. It stands there for as long as there is something to stop. */
export function Stop({ now, state: { mine, doing }, talking }: FootProps) {
  if (!now.may.stop) return null;
  const isStopping = mine.some((one) => one.sent.kind === "interrupt" && isGoing(one));
  return (
    <Sign name={WORDS.stop} disabled={isStopping || doing !== null} onClick={() => void talking.halt()}>
      <rect x="3.5" y="3.5" width="9" height="9" rx="1.5" className={styles.square} />
    </Sign>
  );
}

/** What can be sent after a slash, each with what it does. A tap puts it into the field and sends nothing. */
function Commands({ draft, commands, onTake }: { draft: string; commands: readonly Command[]; onTake: (command: string) => void }) {
  const found = matching(draft, commands);
  if (found === null) return null;
  return (
    <div className={styles.commands}>
      <Heard live>{WORDS.commandsFound(found.length)}</Heard>
      <ul className={styles.list}>
        {found.map(({ command, does }) => (
          <li key={command}>
            <TapRow title={does} under={command} onTap={() => onTake(command)} />
          </li>
        ))}
      </ul>
      <p className={styles.about}>{WORDS.menus}</p>
    </div>
  );
}
