"use client";

import { type RefObject, memo, useEffect, useMemo, useRef, useState } from "react";
import { Button, classes } from "../../../sdk";
import type { Entry, PageRead, PartRead } from "../entities/contract";
import { blocksOf } from "../entities/marked";
import type { End, ReadingState } from "../use-cases/reading";
import styles from "./Article.module.css";
import { WORDS } from "./words";
import { type Around, AroundProvider, Nodes } from "./tree/Tree";

interface ArticleProps {
  readonly text: RefObject<HTMLDivElement | null>;
  readonly state: ReadingState & { readonly page: PageRead };
  readonly onMore: (end: End) => void;
}

/** A page's text, as far as it is here: a long one is read on in parts (ADR-045 I21). */
export function Article({ text, state: { page, parts, loading, stuck }, onMore }: ArticleProps) {
  const first = parts[0]?.number ?? 0;
  const last = parts.at(-1)?.number ?? 0;
  return (
    <div ref={text} className={styles.text}>
      {first > 0 && (
        <div className={styles.end}>
          <Button onClick={() => onMore("before")} disabled={loading === "before"}>
            {WORDS.earlier}
          </Button>
          {stuck === "before" && <p role="status">{WORDS.stuck}</p>}
        </div>
      )}
      {parts.map((part) => (
        <Part key={`${page.edition} ${part.number}`} part={part} title={page.title} contents={page.contents} view={page.view} />
      ))}
      {last < page.parts - 1 && (
        <After key={last} stuck={stuck === "after"} onNear={() => onMore("after")} />
      )}
    </div>
  );
}

/** Reads on before the reader is there: two screens ahead. A button for who has no such eye. */
function After({ stuck, onNear }: { stuck: boolean; onNear: () => void }) {
  const place = useRef<HTMLDivElement>(null);
  const near = useRef(onNear);
  useEffect(() => {
    near.current = onNear;
  });
  useEffect(() => {
    if (place.current === null || stuck) return undefined;
    const seen = new IntersectionObserver((all) => all.some((one) => one.isIntersecting) && near.current(), {
      rootMargin: "0% 0% 200% 0%",
    });
    seen.observe(place.current);
    return () => seen.disconnect();
  }, [stuck]);
  return (
    <div ref={place} className={styles.end}>
      <p role="status">{stuck ? WORDS.stuck : WORDS.loading}</p>
      <Button onClick={onNear}>{WORDS.further}</Button>
    </div>
  );
}

interface PartProps {
  readonly part: PartRead;
  readonly title: string;
  readonly contents: readonly Entry[];
  readonly view: string | null;
}

/** One part. It is drawn once and stays as it is, whatever comes beside it. */
const Part = memo(function Part({ part, title, contents, view }: PartProps) {
  const resting = useResting();
  const blocks = useMemo(() => blocksOf(part), [part]);
  const sections = useMemo(() => new Map(contents.map((entry) => [entry.place, entry])), [contents]);
  return (
    <div className={classes(styles.part, resting && styles.resting)}>
      {blocks.map(({ number, shown }) => {
        const block = part.blocks[number];
        const section = sections.get(block?.section ?? null);
        const around: Around = { needs: part.needs, depth: section?.depth ?? 1, section: section?.title ?? title, title, view };
        // The page's own title stands above the text already, unless a draft changed it.
        const isTitle = block?.node.kind === "heading" && block.node.has["level"] === "1" && shown.every(({ mark }) => mark === null);
        if (isTitle) return null;
        return (
          <div key={number} data-block={`${part.number}.${number}`} className={styles.block}>
            <AroundProvider value={around}>
              <Nodes of={shown} />
            </AroundProvider>
          </div>
        );
      })}
    </div>
  );
});

/**
 * True once the part was laid out: only then does the browser know its size, and
 * only then may it be left out of the layout. Else what is above the reader
 * would grow as they come near it.
 */
function useResting(): boolean {
  const [resting, setResting] = useState(false);
  useEffect(() => {
    let frame = requestAnimationFrame(() => {
      frame = requestAnimationFrame(() => setResting(true));
    });
    return () => cancelAnimationFrame(frame);
  }, []);
  return resting;
}
