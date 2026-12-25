import { memo, useMemo } from "react";
import { type Block, type List, type Span, blocksOf } from "../entities/said";
import styles from "./Said.module.css";

/** An agent's reply, laid out from its tree: elements of the app's own, and text. */
export const Said = memo(function Said({ text }: { text: string }) {
  const blocks = useMemo(() => blocksOf(text), [text]);
  return (
    <div className={styles.said} dir="auto">
      {blocks.map((block, at) => (
        <OneBlock key={at} block={block} />
      ))}
    </div>
  );
});

function OneBlock({ block }: { block: Block }) {
  switch (block.kind) {
    case "paragraph":
      return (
        <p className={styles.lines} dir="auto">
          <Spans spans={block.spans} />
        </p>
      );
    case "heading":
      return (
        <h3 className={styles.heading} dir="auto">
          <Spans spans={block.spans} />
        </h3>
      );
    case "code":
      return (
        <pre className={styles.code} dir="ltr">
          {block.text}
        </pre>
      );
    case "list":
      return <Items list={block} />;
  }
}

function Items({ list: { ordered, from, items } }: { list: List }) {
  const all = items.map(({ spans, under }, at) => (
    <li key={at} className={styles.lines}>
      <Spans spans={spans} />
      {under.map((list, one) => (
        <Items key={one} list={list} />
      ))}
    </li>
  ));
  return ordered ? (
    <ol className={styles.list} start={from}>
      {all}
    </ol>
  ) : (
    <ul className={styles.list}>{all}</ul>
  );
}

const Spans = ({ spans }: { spans: readonly Span[] }) =>
  spans.map((span, at) => {
    if (span.kind === "bold") {
      return (
        <strong key={at}>
          <Spans spans={span.spans} />
        </strong>
      );
    }
    return span.kind === "code" ? <code key={at}>{span.text}</code> : span.text;
  });
