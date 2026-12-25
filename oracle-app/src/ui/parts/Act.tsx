"use client";

import { type ReactNode, useEffect, useRef, useState } from "react";
import type { Action, Opens } from "../../entities/contract/shared";
import { addressOf } from "../../entities/route";
import { TODAY } from "../base-path";
import { useActions, useHasScreen, useHost } from "../host";
import { WORDS, wordsOfNote } from "../words";
import styles from "./Act.module.css";
import { Button, LinkButton } from "./Button";
import { Field } from "./Field";
import { TapRow } from "./TapRow";

/** Today's page at the place the engine names. */
export const todayAt = ({ to, query }: Opens): string => addressOf({ path: TODAY }, {}, { open: to, ...query });

interface Acting {
  readonly action: Action;
  /** Opens the stop with this key, as the screen it is asked on does. */
  readonly onStop: (key: string) => void;
}

/** What a tap does: it leaves for today's page, or it does something here. */
type Tap = { readonly href: string } | { readonly go: (note?: string) => void };

/** Null where this app has no screen for it. */
function useTap({ confirm, opens }: Action, onStop: Acting["onStop"]): Tap | null {
  const actions = useActions();
  const { navigation } = useHost();
  const hasScreen = useHasScreen(opens?.to ?? "");
  if (confirm !== null) return { go: (...note) => void actions.ask(confirm, ...note) };
  switch (opens?.kind) {
    case "today":
      return { href: todayAt(opens) };
    case "stop":
      return { go: () => onStop(opens.to) };
    case "screen":
      return hasScreen ? { go: () => navigation.go(opens.to, opens.query) } : null;
    default:
      return null;
  }
}

interface DrawnProps extends Acting {
  readonly main?: boolean;
  readonly otherwise?: ReactNode;
  /** The button or the row, given where it leads or what its tap does. */
  readonly draw: (tap: { readonly href: string } | { readonly onTap: () => void }) => ReactNode;
}

/** What a button and a row have in common. The field of one that wants a sentence first opens in its place. */
function Drawn({ action, onStop, main = false, otherwise = null, draw }: DrawnProps) {
  const [isOpen, setOpen] = useState(false);
  const tap = useTap(action, onStop);
  if (tap === null) return otherwise;
  if ("href" in tap) return draw(tap);
  const { note } = action;
  if (note === null) return draw({ onTap: () => tap.go() });
  return isOpen ? <Note main={main} note={note} onSaid={tap.go} /> : draw({ onTap: () => setOpen(true) });
}

interface ActProps extends Acting {
  readonly main?: boolean;
  /** What stands there where this app has no screen for it. */
  readonly otherwise?: ReactNode;
}

/** One thing that may be done, as the engine says it: it asks first, or it only shows something. */
export function Act({ main = false, ...acting }: ActProps) {
  const { words } = acting.action;
  return (
    <Drawn
      {...acting}
      main={main}
      draw={(tap) =>
        "href" in tap ? (
          <LinkButton main={main} href={tap.href}>
            {words}
          </LinkButton>
        ) : (
          <Button main={main} onClick={tap.onTap}>
            {words}
          </Button>
        )
      }
    />
  );
}

interface ActRowProps extends Acting {
  readonly title: string;
  readonly says: string;
}

/** The same as an item of a list, with what it does under its name. Where nothing can be done there is no item. */
export function ActRow({ title, says, ...acting }: ActRowProps) {
  if (useTap(acting.action, acting.onStop) === null) return null;
  return (
    <li>
      <Drawn {...acting} draw={(tap) => <TapRow title={title} under={says} {...tap} />} />
    </li>
  );
}

/** What an action wants to know first. It takes the place of what was tapped, and its keyboard too. */
function Note({ main, note, onSaid }: { main: boolean; note: string; onSaid: (said: string) => void }) {
  const [said, setSaid] = useState("");
  const field = useRef<HTMLElement>(null);
  useEffect(() => field.current?.focus(), []);
  const { label, hint } = wordsOfNote(note);
  return (
    <form
      className={styles.note}
      onSubmit={(event) => {
        event.preventDefault();
        if (said.trim() !== "") onSaid(said.trim());
      }}
    >
      <Field label={label} hint={hint} value={said} onChange={setSaid} most={280} ref={field} />
      <Button submit main={main} disabled={said.trim() === ""}>
        {WORDS.goOn}
      </Button>
    </form>
  );
}
