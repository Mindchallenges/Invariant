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

/** Whether there is anything in this app that `opens` leads to. */
export function useLeads(opens: Opens | null): boolean {
  const hasScreen = useHasScreen(opens?.to ?? "");
  return opens !== null && (opens.kind !== "screen" || hasScreen);
}

interface LeadsProps {
  readonly opens: Opens | null;
  readonly onStop: (key: string) => void;
  /** The look of what is no figure in a line of text, whether it leads anywhere or not. */
  readonly className?: string | undefined;
  readonly children: ReactNode;
}

/** A figure that leads to what it counts, as a link in its own line of text. */
export function Leads({ opens, onStop, className, children }: LeadsProps) {
  const leads = useLeads(opens);
  if (opens === null || !leads) return <span className={className}>{children}</span>;
  const look = className ?? styles.leads;
  switch (opens.kind) {
    case "today":
      return (
        <a className={look} href={todayAt(opens)}>
          {children}
        </a>
      );
    case "stop":
      return (
        <button type="button" className={look} onClick={() => onStop(opens.to)}>
          {children}
        </button>
      );
    case "screen":
      return (
        <ScreenLink screen={opens.to} query={opens.query} className={look}>
          {children}
        </ScreenLink>
      );
  }
}
