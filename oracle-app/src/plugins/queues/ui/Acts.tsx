"use client";

import { type ReactNode, useEffect, useRef, useState } from "react";
import {
  Button,
  Field,
  LinkButton,
  ScreenLink,
  TODAY,
  addressOf,
  useActions,
  useHasScreen,
  useHost,
} from "../../../sdk";
import { grouped } from "../entities/acts";
import type { Action, Opens } from "../entities/contract";
import styles from "./Acts.module.css";
import { WORDS, wordsOfNote } from "./words";

/** Today's page at the place the engine names. */
const todayAt = ({ to, query }: Opens) => addressOf({ path: TODAY }, {}, { open: to, ...query });

interface ActProps {
  readonly action: Action;
  readonly main?: boolean;
  readonly onStop: (key: string) => void;
  /** What stands there where this app has no screen for it. */
  readonly otherwise?: ReactNode;
}

/** One thing that may be done, as the engine says it: it asks first, or it only shows something. */
export function Act({ action, main = false, onStop, otherwise = null }: ActProps) {
  const actions = useActions();
  const { navigation } = useHost();
  const { confirm, opens, note, words } = action;
  const hasScreen = useHasScreen(opens?.to ?? "");
  if (confirm !== null) {
    return note === null ? (
      <Button main={main} onClick={() => void actions.ask(confirm)}>
        {words}
      </Button>
    ) : (
      <ActWithNote words={words} main={main} note={note} onAsk={(said) => void actions.ask(confirm, said)} />
    );
  }
  switch (opens?.kind) {
    case "today":
      return (
        <LinkButton main={main} href={todayAt(opens)}>
          {words}
        </LinkButton>
      );
    case "stop":
      return (
        <Button main={main} onClick={() => onStop(opens.to)}>
          {words}
        </Button>
      );
    case "screen":
      return hasScreen ? (
        <Button main={main} onClick={() => navigation.go(opens.to, opens.query)}>
          {words}
        </Button>
      ) : (
        otherwise
      );
    default:
      return otherwise;
  }
}

/** An action that wants a sentence first. The field opens in the button's place. */
function ActWithNote({ words, main, note, onAsk }: { words: string; main: boolean; note: string; onAsk: (said: string) => void }) {
  const [isOpen, setOpen] = useState(false);
  const [said, setSaid] = useState("");
  const field = useRef<HTMLElement>(null);
  // It takes the place of the button that was tapped, and its keyboard too.
  useEffect(() => {
    if (isOpen) field.current?.focus();
  }, [isOpen]);
  if (!isOpen) {
    return (
      <Button main={main} onClick={() => setOpen(true)}>
        {words}
      </Button>
    );
  }
  const { label, hint } = wordsOfNote(note);
  return (
    <form
      className={styles.note}
      onSubmit={(event) => {
        event.preventDefault();
        if (said.trim() !== "") onAsk(said.trim());
      }}
    >
      <Field label={label} hint={hint} value={said} onChange={setSaid} most={280} ref={field} />
      <Button submit main={main} disabled={said.trim() === ""}>
        {WORDS.goOn}
      </Button>
    </form>
  );
}

/** The actions of a sheet in the engine's order, the first as the main button (board 3). */
export function Acts({ actions, onStop }: { actions: readonly Action[]; onStop: (key: string) => void }) {
  return grouped(actions).map((row, n) => (
    <div key={row[0]?.id} className={row.length > 1 ? styles.pair : styles.one}>
      {row.map((action, at) => (
        <Act key={action.id} action={action} main={n === 0 && at === 0} onStop={onStop} />
      ))}
    </div>
  ));
}

/** A figure that leads to what it counts, as a link in its own line of text. */
export function Leads({ opens, onStop, children }: { opens: Opens | null; onStop: (key: string) => void; children: ReactNode }) {
  const hasScreen = useHasScreen(opens?.to ?? "");
  switch (opens?.kind) {
    case "today":
      return (
        <a className={styles.leads} href={todayAt(opens)}>
          {children}
        </a>
      );
    case "stop":
      return (
        <button type="button" className={styles.leads} onClick={() => onStop(opens.to)}>
          {children}
        </button>
      );
    case "screen":
      return hasScreen ? (
        <ScreenLink screen={opens.to} query={opens.query} className={styles.leads}>
          {children}
        </ScreenLink>
      ) : (
        <span>{children}</span>
      );
    default:
      return <span>{children}</span>;
  }
}
