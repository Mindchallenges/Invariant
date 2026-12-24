import type { ReactNode } from "react";
import { classes } from "../../../sdk";
import { chaptersOf } from "../entities/chapters";
import type { Leaf } from "../entities/contract";
import type { Where } from "../entities/where";
import styles from "./Chapters.module.css";
import { To } from "./To";
import { WORDS } from "./words";

interface ChaptersProps {
  readonly project: string;
  readonly draft?: string | null;
  readonly leaves: readonly Leaf[];
  /** The page that is open. */
  readonly current?: string;
  /** What stands under that one: its own sections. */
  readonly inside?: ReactNode;
  readonly onGo?: () => void;
  /** The part that was opened by a tap, for who remembers it. */
  readonly part?: string | null;
  readonly onPart?: (part: string | null) => void;
}

/** A book's own table of contents: its parts, and the one that is read opened. */
export function Chapters({ project, draft = null, leaves, current, inside, onGo, part = null, onPart }: ChaptersProps) {
  const row = (leaf: Leaf) => {
    const to: Where = { project, page: leaf.page, need: null, place: null, draft };
    return (
      <li key={leaf.page}>
        <To
          to={to}
          current={leaf.page === current}
          className={classes(styles.leaf, leaf.depth > 2 && styles.deeper)}
          {...(onGo ? { onGo } : {})}
        >
          {leaf.title}
        </To>
        {leaf.page === current && inside}
      </li>
    );
  };
  return (
    <ul className={styles.chapters}>
      {chaptersOf(leaves).map(({ title, leaves: pages }, at) => {
        const [only] = pages;
        if (title === null) return pages.map(row);
        if (pages.length === 1 && only !== undefined) return row(only);
        return (
          <li key={at}>
            <details
              open={title === part || pages.some(({ page }) => page === current)}
              onToggle={({ currentTarget: { open } }) => {
                if (open !== (title === part)) onPart?.(open ? title : null);
              }}
            >
              <summary className={styles.part}>
                {title} <span className={styles.count}>{WORDS.pages(pages.length)}</span>
              </summary>
              <ul className={styles.leaves}>{pages.map(row)}</ul>
            </details>
          </li>
        );
      })}
    </ul>
  );
}
