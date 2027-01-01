"use client";

import type { ReactNode } from "react";
import type { Opens } from "../entities/contract";
import { Leads, useLeads } from "./Acts";
import styles from "./LeadRows.module.css";
import { block } from "./scrolling";

/** A list of rows across the page, each of which leads to what it counts (boards 32 and 38). */
export const LeadRows = ({ children }: { children: ReactNode }) => (
  <ul className={styles.rows} {...block}>
    {children}
  </ul>
);

interface LeadRowProps {
  readonly opens: Opens | null;
  readonly title: ReactNode;
  readonly under: string;
  readonly onStop: (key: string) => void;
}

/** One of them: two lines, and a sign that points on where it leads anywhere in this app. */
export function LeadRow({ opens, title, under, onStop }: LeadRowProps) {
  const leads = useLeads(opens);
  return (
    <li>
      <Leads opens={opens} onStop={onStop} className={styles.row}>
        <span className={styles.names}>
          <span className={styles.title}>{title}</span> <span className={styles.under}>{under}</span>
        </span>
        {leads && (
          <svg className={styles.sign} viewBox="0 0 16 16" aria-hidden="true">
            <path d="m6 3 5 5-5 5" />
          </svg>
        )}
      </Leads>
    </li>
  );
}
