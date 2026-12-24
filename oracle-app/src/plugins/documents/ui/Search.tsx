"use client";

import { type ReactNode, useEffect } from "react";
import { useHost } from "../../../sdk";
import { type HitRow, type Hits, getDocumentsSearch } from "../entities/contract";
import { Problem } from "./Problem";
import styles from "./Search.module.css";
import { useAsking } from "./library";
import { WORDS } from "./words";

/** One letter is in every page. */
const LEAST = 2;
const MOST = 200;
/** Milliseconds a typist may take for the next letter. */
const TYPING = 250;

export const isAsked = (words: string) => words.trim() !== "";

interface SearchProps {
  /** What stands in the field, and what it is called. */
  readonly label: string;
  readonly words: string;
  readonly onWords: (words: string) => void;
  /** Only on this page of this project. */
  readonly within?: { readonly project: string; readonly page: string };
  readonly children: (rows: readonly HitRow[]) => ReactNode;
}

/** The search field and, once something is typed, how much was found and where (board 10). */
export function Search({ label, words, onWords, within, children }: SearchProps) {
  const { reader } = useHost();
  const [found, ask] = useAsking<string, Hits>((asked) =>
    reader.read(getDocumentsSearch, { query: { ...within, words: asked } }),
  );
  const typed = words.trim();
  useEffect(() => ask(typed.length < LEAST ? null : typed, TYPING), [ask, typed]);
  return (
    <div role="search" className={styles.search}>
      <input
        type="search"
        name="words"
        className={styles.field}
        aria-label={label}
        placeholder={label}
        value={words}
        maxLength={MOST}
        autoCapitalize="none"
        autoComplete="off"
        spellCheck={false}
        enterKeyHint="search"
        onChange={(event) => onWords(event.target.value)}
      />
      {isAsked(words) && (
        <>
          <p role="status" className={styles.says}>
            {typed.length < LEAST ? WORDS.shorter : (found.data?.says ?? (found.problem ? "" : WORDS.finding))}
          </p>
          {found.problem !== null && <Problem why={found.problem} />}
          {found.data !== null && children(found.data.rows)}
        </>
      )}
    </div>
  );
}
