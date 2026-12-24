"use client";

import { type ReactNode, createContext, useContext, useId } from "react";
import { classes } from "../css";
import styles from "./Choice.module.css";
import { Tick } from "./Tick";

interface ChoicesProps {
  /** The question these are the answers to. */
  readonly question: string;
  /** What helps to answer it: "You may take more than one." */
  readonly hint?: string | undefined;
  /** Several may be taken: boxes in place of rings. */
  readonly many?: boolean;
  /** Rows with a line between them, for short ones on a sheet; else a card each. */
  readonly rows?: boolean;
  readonly picked: readonly string[];
  readonly onPick: (picked: readonly string[]) => void;
  readonly children: ReactNode;
}

interface Group extends Pick<ChoicesProps, "picked"> {
  readonly name: string;
  readonly many: boolean;
  pick(value: string, on: boolean): void;
}

const Around = createContext<Group | null>(null);

/** A group of choices, a card or a row each. */
export function Choices({ question, hint, many = false, rows = false, picked, onPick, children }: ChoicesProps) {
  const name = useId();
  const pick = (value: string, on: boolean) => {
    if (!many) return onPick([value]);
    const others = picked.filter((one) => one !== value);
    onPick(on ? [...others, value] : others);
  };
  return (
    <fieldset className={classes(styles.choices, rows ? styles.rows : styles.cards)}>
      <legend className={styles.question}>{question}</legend>
      {hint !== undefined && <p className={styles.hint}>{hint}</p>}
      <div className={styles.all}>
        <Around.Provider value={{ name, many, picked, pick }}>{children}</Around.Provider>
      </div>
    </fieldset>
  );
}

interface ChoiceProps {
  readonly value: string;
  readonly title: ReactNode;
  /** A word at its right: "now". */
  readonly mark?: ReactNode;
  /** What of it is tapped for itself, a picture that opens, and picks nothing. */
  readonly inside?: ReactNode;
  /** What it leads to, heard with it. */
  readonly children?: ReactNode;
}

/** One of them. A tap anywhere on it picks it, but for what is `inside`. */
export function Choice({ value, title, mark, inside, children }: ChoiceProps) {
  const group = useContext(Around);
  const about = useId();
  if (group === null) throw new Error("a choice stands in its group");
  const picked = group.picked.includes(value);
  const told = children === undefined ? {} : { "aria-describedby": about };
  return (
    <div className={classes(styles.choice, picked && styles.picked)}>
      <label className={styles.whole}>
        <Tick box={group.many} name={group.name} on={picked} onChange={(on) => group.pick(value, on)} {...told} />
        <span className={styles.title}>{title}</span>
        {mark !== undefined && <span className={styles.mark}>{mark}</span>}
      </label>
      {inside !== undefined && <div className={styles.inside}>{inside}</div>}
      {children !== undefined && (
        <div id={about} className={styles.about}>
          {children}
        </div>
      )}
    </div>
  );
}
