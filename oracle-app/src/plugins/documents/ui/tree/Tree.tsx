"use client";

import { createContext, useContext } from "react";
import { classes } from "../../../../sdk";
import type { NeedRead } from "../../entities/contract";
import type { MarkKind, Shown } from "../../entities/marked";
import { WORDS } from "../words";
import { KINDS, UNKNOWN } from "./kinds";
import styles from "./tree.module.css";

/** What a node is drawn with, besides itself: what is known of the page around it. */
export interface Around {
  readonly needs: Readonly<Record<string, NeedRead>>;
  /** How deep the section stands that holds it: 1 for the page itself. */
  readonly depth: number;
  /** What the section is called. */
  readonly section: string;
  /** What the page is called, so that nothing on it says so again. */
  readonly title: string;
  /** The need whose drawing belongs to the page. */
  readonly view: string | null;
}

const Surroundings = createContext<Around>({ needs: {}, depth: 1, section: "", title: "", view: null });
export const AroundProvider = Surroundings.Provider;
export const useAround = (): Around => useContext(Surroundings);

/** Nodes, one after the other. */
export function Nodes({ of }: { of: readonly Shown[] }) {
  return of.map((shown, at) => <Drawn key={at} shown={shown} />);
}

/**
 * One node of a page's tree, by its kind's own component. A kind nobody knows
 * is what it says. No text is ever taken for markup.
 */
export function Drawn({ shown }: { shown: Shown }) {
  const { Draw, mark } = Object.hasOwn(KINDS, shown.node.kind) ? (KINDS[shown.node.kind] ?? UNKNOWN) : UNKNOWN;
  const drawn = <Draw shown={shown} />;
  if (shown.mark === null || mark === "within") return drawn;
  if (mark === "line") return shown.mark === "gone" ? <del>{drawn}</del> : <ins>{drawn}</ins>;
  return (
    <div className={markOf(shown.mark)}>
      {drawn}
      <About shown={shown} />
    </div>
  );
}

/** How a mark looks. It is told by the line at its edge and by words as well. */
export const markOf = (mark: MarkKind | null): string | undefined =>
  mark === null ? undefined : classes(styles.marked, mark === "gone" && styles.gone);

/** The words under a run of marks; nothing inside one. */
export function About({ shown: { mark, ends } }: { shown: Shown }) {
  return mark !== null && ends ? <span className={styles.about}>{WORDS.marked[mark]}</span> : null;
}

/** The names a node can be reached by, for `PlaceIn` to find. No `id`: a page
 * could take a name of the app's own with one. */
export const placesOf = ({ node }: Shown) => ({ "data-places": node.has["places"] });
