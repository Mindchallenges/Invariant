"use client";

import { Technical, classes } from "../../../../sdk";
import type { NeedRead } from "../../entities/contract";
import { isSaidIn } from "../../entities/said";
import { placesIn } from "../../entities/section";
import { beside } from "../../entities/where";
import { Titled } from "../NoteMark";
import { StructureView } from "../StructureView";
import { To, useOpen } from "../To";
import { WORDS } from "../words";
import { About, Nodes, markOf, placesOf, useAround } from "./Tree";
import { type DrawProps, headingAt } from "./kinds";
import styles from "./tree.module.css";

/**
 * A need: what it is and how it stands above its text, and under it where it
 * leads. Its id and its own fields are there for who looks (guideline
 * `oracle.plain-words`). The page's own drawing belongs to one need and stands
 * after that one's text.
 */
export function Need({ shown }: DrawProps) {
  const { needs, view } = useAround();
  const id = shown.node.has["need"] ?? "";
  const head = needs[id];
  // Its own mark is about what is said above its text; what is new or gone is so as a whole.
  const whole = shown.mark !== "changed";
  return (
    <section {...placesOf(shown)} className={classes(styles.need, whole && markOf(shown.mark))}>
      {head !== undefined && (
        <div className={whole ? undefined : markOf(shown.mark)}>
          <Head head={head} places={placesIn(shown.node)} />
          {!whole && <About shown={shown} />}
        </div>
      )}
      <Nodes of={shown.nodes} />
      {head !== undefined && <Foot head={head} />}
      {whole && <About shown={shown} />}
      {view === id && shown.mark !== "gone" && <StructureView need={id} />}
    </section>
  );
}

function Head({ head, places }: { head: NeedRead; places: readonly string[] }) {
  const { depth, title } = useAround();
  const At = headingAt(depth + 1);
  // The need a page is about: its title and how it stands are said at the page's head, and its notes stand there.
  if (isSaidIn(title, head.title)) return null;
  return (
    <>
      <p className={styles.word}>{[head.word, head.status].filter(Boolean).join(", ")}</p>
      <Titled section={places.length === 0 ? null : { places, need: head.id, heading: head.title, isTop: false }}>
        <At className={styles.needTitle}>{head.title}</At>
      </Titled>
    </>
  );
}

function Foot({ head }: { head: NeedRead }) {
  const count = head.links.reduce((sum, { to }) => sum + to.length, 0);
  return (
    <div className={styles.foot}>
      {count > 0 && (
        <details>
          <summary className={styles.leads}>{WORDS.links(count)}</summary>
          <dl className={styles.linked}>
            {head.links.map((link) => (
              <Linked key={link.name} link={link} />
            ))}
          </dl>
        </details>
      )}
      <Technical details={[{ name: WORDS.id, value: head.id }, ...head.fields]} />
    </div>
  );
}

function Linked({ link: { name, to } }: { link: NeedRead["links"][number] }) {
  const open = useOpen();
  return (
    <>
      <dt className={styles.linkedName}>{name}</dt>
      {to.map(({ id, title, page }) => (
        <dd key={id} className={styles.linkedTo}>
          {page === null || open === null ? (
            <span className={styles.linkedRow}>
              {title}, {WORDS.notHere}
            </span>
          ) : (
            <To to={beside(open.where, page, id)} className={classes(styles.link, styles.linkedRow)}>
              {title}
            </To>
          )}
        </dd>
      ))}
    </>
  );
}
