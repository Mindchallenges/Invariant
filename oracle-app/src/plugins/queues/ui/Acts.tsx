"use client";

import type { ReactNode } from "react";
import { Act, ScreenLink, todayAt, useHasScreen } from "../../../sdk";
import { grouped } from "../entities/acts";
import type { Action, Opens } from "../entities/contract";
import styles from "./Acts.module.css";

interface ActsProps {
  readonly actions: readonly Action[];
  /** The first is the main button: nothing above it is. */
  readonly hasMain?: boolean;
  readonly onStop: (key: string) => void;
}

/** The actions of a sheet in the engine's order (board 3). */
export function Acts({ actions, hasMain = true, onStop }: ActsProps) {
  return grouped(actions).map((row, n) => (
    <div key={row[0]?.id} className={row.length > 1 ? styles.pair : styles.one}>
      {row.map((action, at) => (
        <Act key={action.id} action={action} main={hasMain && n === 0 && at === 0} onStop={onStop} />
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
