"use client";

import { useEffect, useRef } from "react";
import { classes, useHost } from "../../../sdk";
import { type BookPages, type PageRead, getDocumentsBook } from "../entities/contract";
import { type Where, beside, queryOf } from "../entities/where";
import { Chapters } from "./Chapters";
import styles from "./PageScreen.module.css";
import { Problem } from "./Problem";
import { To } from "./To";
import { useAsking } from "./library";

/** Sections deeper than this are found by reading. */
const DEEPEST = 3;

interface ContentsProps {
  readonly where: Where;
  readonly page: PageRead;
  readonly onGo?: () => void;
}

/** Where one can go from here: the pages of this book, and under the open one its sections. */
export function Contents({ where, page, onGo }: ContentsProps) {
  const { reader } = useHost();
  const { project, draft } = where;
  const [{ data, problem }, ask] = useAsking<string, BookPages>(() =>
    reader.read(getDocumentsBook, { query: queryOf({ project, page: null, need: null, place: null, draft }) }),
  );
  // Another edition may have other pages.
  useEffect(() => ask(page.edition), [ask, page.edition]);
  const list = useRef<HTMLDivElement>(null);
  const isThere = data !== null;
  useEffect(() => {
    if (isThere) showCurrent(list.current);
  }, [isThere, page.page]);

  const sections = page.contents.filter(({ depth, place }) => depth > 1 && depth <= DEEPEST && place !== null);
  const going = onGo ? { onGo } : {};
  const inside = sections.length > 0 && (
    <ul className={styles.contents}>
      {sections.map(({ title, place, depth }) => (
        <li key={place}>
          <To to={beside(where, page.page, place)} className={classes(styles.entry, depth > 2 && styles.inner)} {...going}>
            {title}
          </To>
        </li>
      ))}
    </ul>
  );
  return (
    <div ref={list}>
      {problem !== null && data === null && <Problem why={problem} />}
      {data !== null && (
        <Chapters project={project} draft={draft} leaves={data.leaves} current={page.page} inside={inside} {...going} />
      )}
    </div>
  );
}

/** Brings the open page to the top of its own list, and moves nothing else on the screen. */
function showCurrent(list: HTMLElement | null): void {
  const current = list?.querySelector("[aria-current]");
  let box = list?.parentElement ?? null;
  while (box !== null && box !== document.body && box.scrollHeight <= box.clientHeight) box = box.parentElement;
  if (!current || box === null || box === document.body) return;
  const by = current.getBoundingClientRect().top - box.getBoundingClientRect().top;
  if (by > box.clientHeight / 3) box.scrollTop += by - box.clientHeight / 3;
}
