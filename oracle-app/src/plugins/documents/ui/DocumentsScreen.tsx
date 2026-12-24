"use client";

import { type RefObject, useEffect, useRef, useState } from "react";
import { Ago, classes, tintOf, useHere, useHost, usePolled, useQuery } from "../../../sdk";
import { type Books, type Fresh, getDocuments } from "../entities/contract";
import { BookRows } from "./BookRows";
import styles from "./DocumentsScreen.module.css";
import { HitRows } from "./HitRows";
import { Problem } from "./Problem";
import rows from "./Rows.module.css";
import { Search, isAsked } from "./Search";
import { To } from "./To";
import { LENT } from "./library";
import { WORDS } from "./words";

/** The library: one search over every project, what's new, and every book (boards 9 and 10). */
export function DocumentsScreen() {
  const { reader } = useHost();
  const { data, problem } = usePolled(() => reader.read(getDocuments));
  const { words, open, part, say } = useSaid();
  const whole = useRef<HTMLDivElement>(null);
  useBack(whole, data !== null);
  if (data === null) return problem === null ? <p role="status">{WORDS.opening}</p> : <Problem why={problem} />;
  return (
    <div ref={whole} className={styles.library}>
      <p className={styles.asked}>{data.asked}</p>
      {data.searchable ? (
        <Search label={data.searching} words={words} onWords={(next) => say({ ...NOTHING, words: next })}>
          {(found) => <HitRows rows={found} open={open} onOpen={(project) => say({ ...NOTHING, words, open: project })} />}
        </Search>
      ) : <p>{data.searching}</p>}
      {!(data.searchable && isAsked(words)) && (
        <div className={styles.parts}>
          <New books={data} />
          <section>
            <h2 className={styles.head}>{WORDS.books}</h2>
            <BookRows
              books={data.books}
              open={open}
              onOpen={(project) => say({ ...NOTHING, open: project })}
              part={part}
              onPart={(next) => say({ ...NOTHING, open, part: next })}
            />
          </section>
        </div>
      )}
    </div>
  );
}

interface Said {
  readonly words: string;
  /** The project that is open in place. */
  readonly open: string | null;
  /** The part of its book that is open. */
  readonly part: string | null;
}

const NOTHING: Said = { words: "", open: null, part: null };

/** What is typed and what is open stand in the address too, so that Back brings them back. */
function useSaid(): Said & { readonly say: (next: Said) => void } {
  const query = useQuery();
  const here = useHere();
  const [said, setSaid] = useState<Said | null>(null);
  const now = said ?? { words: query?.["words"] ?? "", open: query?.["open"] ?? null, part: query?.["part"] ?? null };
  return {
    ...now,
    say(next) {
      setSaid(next);
      const { words, open, part } = next;
      here.replace({
        ...(isAsked(words) ? { words } : {}),
        ...(open === null ? {} : { open }),
        ...(part === null ? {} : { part }),
      });
    },
  };
}

/**
 * Comes back as far down as the library was, once there is so much of it again.
 * A tap on its tab is a new step of the history and begins at the top.
 */
function useBack(whole: RefObject<HTMLElement | null>, isThere: boolean): void {
  useEffect(() => {
    const element = whole.current;
    if (!isThere || element === null) return undefined;
    let down = LENT.steps.kept();
    const back = () => {
      // A pixel less: a screen stands at parts of one, and its height is said in whole ones.
      if (down === null || document.documentElement.scrollHeight - window.innerHeight < down - 1) return;
      window.scrollTo(0, down);
      down = null;
    };
    back();
    const grown = new ResizeObserver(back);
    grown.observe(element);
    // Before the tap opens anything: the next step of the history is another one.
    const tapped = () => {
      down = null;
      LENT.steps.keep(window.scrollY);
    };
    window.addEventListener("click", tapped, true);
    return () => {
      grown.disconnect();
      window.removeEventListener("click", tapped, true);
    };
  }, [whole, isThere]);
}

function New({ books: { fresh, more } }: { books: Books }) {
  return (
    <section>
      <h2 className={styles.head}>{WORDS.fresh}</h2>
      {fresh.length === 0 && <p className={styles.empty}>{WORDS.nothingFresh}</p>}
      <ul className={rows.rows}>
        {fresh.map((one) => (
          <li key={`${one.project} ${one.page}`} className={rows.row}>
            <NewPage one={one} />
          </li>
        ))}
      </ul>
      {more !== null && <p className={styles.empty}>{more}</p>}
    </section>
  );
}

function NewPage({ one }: { one: Fresh }) {
  return (
    <To to={{ project: one.project, page: one.page, need: null, place: null, draft: null }} className={rows.whole}>
      <span className={rows.second}>
        <span className={classes(rows.project, tintOf(one.tint))}>{one.name}</span>
        {one.when !== null && (
          <>
            , <Ago since={one.when} />
          </>
        )}
      </span>
      <span className={rows.title}>{one.title}</span>
      <span className={rows.second}>{one.what}</span>
    </To>
  );
}
