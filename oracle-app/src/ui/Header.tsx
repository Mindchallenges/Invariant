"use client";

import Link from "next/link";
import type { PollState } from "../entities/poll";
import type { Clock } from "../use-cases/ports";
import styles from "./Header.module.css";
import { TODAY } from "./base-path";
import { Age } from "./parts/Age";
import { Notices } from "./parts/Notices";
import { WORDS, wordsOfHeader } from "./words";

export interface HeaderTab {
  readonly title: string;
  readonly href: string;
  readonly current: boolean;
}

interface HeaderProps {
  readonly tabs: readonly HeaderTab[];
  readonly state: PollState<{ readonly warning: string | null }>;
  readonly clock: Clock;
}

/**
 * The header, on every screen (interfaces/oracle-app/screens, "The header, on
 * every screen"). The way to today's page goes when that page does (ADR-045 I27C).
 */
export function Header({ tabs, state, clock }: HeaderProps) {
  return (
    <header>
      <div className={styles.row}>
        <div className={styles.head}>
          <div>
            <h1 className={styles.title}>{WORDS.title}</h1>
            <Age state={state} clock={clock} />
          </div>
          <a className={styles.today} href={TODAY}>
            {WORDS.today}
          </a>
        </div>
        {tabs.length > 0 && (
          <nav className={styles.screens} aria-label={WORDS.screens}>
            <ul className={styles.bar}>
              {tabs.map(({ title, href, current }) => (
                <li key={href}>
                  <Link href={href} className={styles.tab} aria-current={current ? "page" : undefined}>
                    {title}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        )}
      </div>
      <Notices
        say={[
          state.data?.warning ?? null,
          state.problem && wordsOfHeader(state.problem, state.failures),
        ]}
      />
    </header>
  );
}
