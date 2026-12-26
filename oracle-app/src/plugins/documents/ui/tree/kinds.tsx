"use client";

import type { ComponentType } from "react";
import { classes } from "../../../../sdk";
import { Diagram } from "./Diagram";
import { Picture } from "./Picture";
import { Link } from "./Link";
import { Need } from "./Need";
import { About, Nodes, markOf, placesOf, useAround } from "./Tree";
import { WORDS } from "../words";
import type { Shown } from "../../entities/marked";
import { placesIn, plainOf } from "../../entities/section";
import { Titled } from "../NoteMark";
import styles from "./tree.module.css";

export interface DrawProps {
  readonly shown: Shown;
}

/** How a kind is drawn, and where the mark of a draft goes: around it, on it, or in its line. */
export interface Kind {
  readonly Draw: ComponentType<DrawProps>;
  readonly mark: "around" | "within" | "line";
}

/** A text, or what the node holds: never both. */
export function Inside({ shown }: DrawProps) {
  return shown.node.text ?? <Nodes of={shown.nodes} />;
}

const has = ({ node }: Shown, name: string): string | undefined => node.has[name];

/** A number a page gave, or nothing for what is none. */
const number = (text: string | undefined) => (text !== undefined && /^\d{1,9}$/.test(text) ? Number(text) : undefined);

const Break = () => <br />;
const Strong = ({ shown }: DrawProps) => (
  <strong {...placesOf(shown)}>
    <Inside shown={shown} />
  </strong>
);
const Emphasis = ({ shown }: DrawProps) => (
  <em {...placesOf(shown)}>
    <Inside shown={shown} />
  </em>
);
const Literal = ({ shown }: DrawProps) => (
  <code {...placesOf(shown)} className={styles.literal}>
    <Inside shown={shown} />
  </code>
);
const Superscript = ({ shown }: DrawProps) => (
  <sup>
    <Inside shown={shown} />
  </sup>
);
const Subscript = ({ shown }: DrawProps) => (
  <sub>
    <Inside shown={shown} />
  </sub>
);

/** The app's own title is the first heading and the page's the second. */
const HEADINGS = ["h2", "h3", "h4", "h5", "h6"] as const;
export const headingAt = (depth: number) => HEADINGS[Math.min(Math.max(depth, 1), HEADINGS.length) - 1] ?? "h6";

function Heading({ shown }: DrawProps) {
  const level = number(has(shown, "level")) ?? 2;
  const At = headingAt(level);
  const places = placesIn(shown.node);
  return (
    <Titled section={places.length === 0 ? null : { places, need: null, heading: plainOf(shown.node), isTop: false }}>
      <At {...placesOf(shown)} className={classes(styles.heading, styles[`h${Math.min(level, 4)}`])}>
        <Inside shown={shown} />
      </At>
    </Titled>
  );
}

const Paragraph = ({ shown }: DrawProps) => (
  <p {...placesOf(shown)} className={classes(styles.text, has(shown, "title") !== undefined && styles.title)}>
    <Inside shown={shown} />
  </p>
);

/** What only holds others: a section, a footnote. */
const stack = (more?: string): ComponentType<DrawProps> =>
  function Stack({ shown }) {
    return (
      <div {...placesOf(shown)} className={classes(styles.stack, more)}>
        <Inside shown={shown} />
      </div>
    );
  };

const NUMBERINGS: Readonly<Record<string, string | undefined>> = {
  loweralpha: styles.lowerAlpha,
  upperalpha: styles.upperAlpha,
  lowerroman: styles.lowerRoman,
  upperroman: styles.upperRoman,
};

function List({ shown }: DrawProps) {
  const inside = <Inside shown={shown} />;
  const numbering = NUMBERINGS[has(shown, "numbering") ?? ""];
  return has(shown, "ordered") === undefined ? (
    <ul {...placesOf(shown)} className={classes(styles.text, styles.list)}>
      {inside}
    </ul>
  ) : (
    <ol {...placesOf(shown)} start={number(has(shown, "start"))} className={classes(styles.text, styles.list, numbering)}>
      {inside}
    </ol>
  );
}

const Item = ({ shown }: DrawProps) => (
  <li {...placesOf(shown)} className={classes(styles.item, markOf(shown.mark))}>
    <Inside shown={shown} />
    <About shown={shown} />
  </li>
);

const Terms = ({ shown }: DrawProps) => (
  <dl {...placesOf(shown)} className={classes(styles.text, styles.terms)}>
    <Inside shown={shown} />
  </dl>
);
const Term = ({ shown }: DrawProps) => (
  <dt {...placesOf(shown)} className={styles.term}>
    <Inside shown={shown} />
  </dt>
);
const Meaning = ({ shown }: DrawProps) => (
  <dd {...placesOf(shown)} className={styles.meaning}>
    <Inside shown={shown} />
  </dd>
);

/** A table that is wider than the page scrolls by itself, with a finger or the keyboard. */
function Table({ shown }: DrawProps) {
  const { section } = useAround();
  const captions = shown.nodes.filter(({ node }) => node.kind !== "row");
  return (
    <div {...placesOf(shown)} className={styles.wide} tabIndex={0} role="region" aria-label={`${WORDS.table}: ${section}`}>
      <table className={styles.table}>
        {captions.length > 0 && (
          <caption className={styles.caption}>
            <Nodes of={captions} />
          </caption>
        )}
        <tbody>
          <Nodes of={shown.nodes.filter(({ node }) => node.kind === "row")} />
        </tbody>
      </table>
    </div>
  );
}

const Row = ({ shown }: DrawProps) => (
  <tr {...placesOf(shown)} className={markOf(shown.mark)}>
    {shown.nodes.map((cell, at) => (
      <Cell key={at} shown={cell} heads={shown.nodes.every(({ node }) => node.has["head"] !== undefined) ? "col" : "row"} />
    ))}
  </tr>
);

function Cell({ shown, heads = "row" }: DrawProps & { readonly heads?: "col" | "row" }) {
  const spans = { colSpan: number(has(shown, "columns")), rowSpan: number(has(shown, "rows")) };
  return has(shown, "head") === undefined ? (
    <td {...placesOf(shown)} {...spans} className={styles.cell}>
      <Inside shown={shown} />
    </td>
  ) : (
    <th {...placesOf(shown)} {...spans} scope={heads} className={classes(styles.cell, styles.head)}>
      <Inside shown={shown} />
    </th>
  );
}

const Code = ({ shown }: DrawProps) => (
  <pre {...placesOf(shown)} className={classes(styles.code, styles.wide)} tabIndex={0} role="region" aria-label={WORDS.code}>
    <code>
      <Inside shown={shown} />
    </code>
  </pre>
);

const Quote = ({ shown }: DrawProps) => (
  <blockquote {...placesOf(shown)} className={classes(styles.stack, styles.quote)}>
    <Inside shown={shown} />
  </blockquote>
);

const CAREFUL = new Set(["attention", "caution", "danger", "error", "warning"]);

const Note = ({ shown }: DrawProps) => (
  <div
    {...placesOf(shown)}
    role="note"
    className={classes(styles.stack, styles.note, CAREFUL.has(has(shown, "tone") ?? "") && styles.careful)}
  >
    <Inside shown={shown} />
  </div>
);

const Rule = () => <hr className={styles.rule} />;

/** A kind the engine has and this page does not: its text is there all the same. */
export const UNKNOWN: Kind = { Draw: Inside, mark: "around" };

/**
 * A component for every kind the engine's tree has (documents/tree.py, `KINDS`).
 * A new kind is a line here and nothing anywhere else.
 */
export const KINDS: Readonly<Record<string, Kind>> = {
  text: { Draw: Inside, mark: "line" },
  strong: { Draw: Strong, mark: "line" },
  emphasis: { Draw: Emphasis, mark: "line" },
  literal: { Draw: Literal, mark: "line" },
  superscript: { Draw: Superscript, mark: "line" },
  subscript: { Draw: Subscript, mark: "line" },
  link: { Draw: Link, mark: "line" },
  image: { Draw: Picture, mark: "line" },
  break: { Draw: Break, mark: "line" },
  section: { Draw: stack(), mark: "around" },
  heading: { Draw: Heading, mark: "around" },
  paragraph: { Draw: Paragraph, mark: "around" },
  list: { Draw: List, mark: "around" },
  item: { Draw: Item, mark: "within" },
  terms: { Draw: Terms, mark: "around" },
  term: { Draw: Term, mark: "within" },
  meaning: { Draw: Meaning, mark: "within" },
  table: { Draw: Table, mark: "around" },
  row: { Draw: Row, mark: "within" },
  cell: { Draw: Cell, mark: "within" },
  code: { Draw: Code, mark: "around" },
  quote: { Draw: Quote, mark: "around" },
  note: { Draw: Note, mark: "around" },
  need: { Draw: Need, mark: "within" },
  diagram: { Draw: Diagram, mark: "around" },
  rule: { Draw: Rule, mark: "around" },
  footnote: { Draw: stack(styles.footnote), mark: "around" },
};
