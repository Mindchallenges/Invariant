"use client";

import type { Core } from "cytoscape";
import { type MouseEvent, useEffect, useMemo, useRef, useState } from "react";
import { lookOfPage, onNewLook, useHost } from "../../../sdk";
import { type View, type ViewPart, getDocumentsView } from "../entities/contract";
import { type Placed, boxAt } from "../entities/placing";
import { type Where, beside } from "../entities/where";
import styles from "./StructureView.module.css";
import { To, useOpen } from "./To";
import { EDGE, elementsOf, measuresOf, placeView, styleOf } from "./drawn";
import { useAsking } from "./library";
import { WORDS } from "./words";
import { useAround } from "./tree/Tree";
import { headingAt } from "./tree/kinds";

/**
 * The id Cytoscape.js looks for before it writes a style element of its own
 * (`stylesheetId` in its source). The page's policy lets no style be written
 * into the page, so an element with that id is there already (ADR-045 D1). It is
 * no `<style>`: a browser refuses even an empty one under this policy, and the
 * library asks only for the id.
 */
const TAKEN_ID = "__________cytoscape_stylesheet";

/** A list longer than this begins folded: it says again what is drawn above it. */
const SHORT_LIST = 12;

/** The view with all its groups, and not one of them. */
const WHOLE = "";

/**
 * What a need is linked with (ADR-045 I23, board 11): a drawing, and the same
 * parts as a list. A tap in either marks the part in both.
 */
export function StructureView({ need }: { need: string }) {
  const { reader } = useHost();
  const open = useOpen();
  const project = open?.where.project ?? "";
  const [group, setGroup] = useState(WHOLE);
  const [{ data: view, answers }, ask] = useAsking<string, View>((of) =>
    reader.read(getDocumentsView, { query: { project, need, ...(of === WHOLE ? {} : { group: of }) } }),
  );
  useEffect(() => ask(group), [ask, group]);
  // Where nothing is linked there is nothing to draw, and nobody asked for it.
  if (view === null || open === null) return null;
  return (
    <figure className={styles.view}>
      <Shown key={answers} view={view} where={open.where} onGroup={setGroup} />
      {group !== WHOLE && (
        <button type="button" className={styles.plain} onClick={() => setGroup(WHOLE)}>
          {WORDS.allGroups}
        </button>
      )}
    </figure>
  );
}

interface ShownProps {
  readonly view: View;
  readonly where: Where;
  readonly onGroup: (group: string) => void;
}

function Shown({ view, where, onGroup }: ShownProps) {
  const [picked, setPicked] = useState<string | null>(null);
  const isFolded = view.folded.length > 0;
  const pick = (id: string | null) => {
    if (isFolded && id !== null) onGroup(id);
    else setPicked(id === picked ? null : id);
  };
  const part = view.parts.find(({ id }) => id === picked);
  const At = headingAt(useAround().depth + 1);
  return (
    <>
      <At className={styles.title}>{view.title}</At>
      <Drawing view={view} picked={picked} onPick={pick} />
      <figcaption className={styles.picked} role="status">
        {part === undefined ? (
          <span className={styles.says}>
            {view.says} {view.more}
          </span>
        ) : (
          <Picked part={part} where={where} />
        )}
      </figcaption>
      <Parts view={view} picked={picked} onPick={pick} where={where} />
    </>
  );
}

const pageOf = (where: Where, { id, page, place }: ViewPart): Where => beside(where, page, place, id);

function Picked({ part, where }: { part: ViewPart; where: Where }) {
  return (
    <>
      <span>
        <strong>{part.title}</strong>. {part.says}
      </span>
      <To to={pageOf(where, part)} className={styles.open}>
        {WORDS.openPage}
      </To>
    </>
  );
}

interface PickProps {
  readonly view: View;
  readonly picked: string | null;
  readonly onPick: (id: string | null) => void;
}

/** One picture to a screen reader, which has the list; a finger picks a box in it. */
function Drawing({ view, picked, onPick }: PickProps) {
  const place = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLDivElement>(null);
  const drawing = useRef<Core | null>(null);
  const width = useWidth(place);
  const [placed, setPlaced] = useState<Placed | null>(null);
  const pickedNow = useRef(picked);

  useEffect(() => {
    if (width === 0) return undefined;
    let left = false;
    void measuresOf(lookOfPage()).then((measures) => {
      if (!left) setPlaced(placeView(view, width, measures));
    });
    return () => {
      left = true;
    };
  }, [view, width]);

  useEffect(() => {
    if (placed === null || place.current === null) return undefined;
    // Set on the element: the page's policy allows no style in its markup.
    place.current.style.setProperty("height", `${placed.height + 2 * EDGE}px`);
    let left = false;
    let undo: () => void = () => undefined;
    // The library is large, and most pages have no view.
    void import("cytoscape").then(({ default: cytoscape }) => {
      if (left) return;
      const made = cytoscape({
        container: canvas.current,
        elements: elementsOf(view, placed),
        style: styleOf(lookOfPage()),
        layout: { name: "preset", fit: false },
        pan: { x: EDGE, y: EDGE },
        userPanningEnabled: false,
        userZoomingEnabled: false,
        boxSelectionEnabled: false,
        autoungrabify: true,
      });
      drawing.current = made;
      mark(made, view, pickedNow.current);
      const leave = onNewLook(() => void made.style(styleOf(lookOfPage())));
      undo = () => {
        leave();
        made.destroy();
        drawing.current = null;
      };
    });
    return () => {
      left = true;
      undo();
    };
  }, [view, placed]);

  useEffect(() => {
    pickedNow.current = picked;
    if (drawing.current !== null) mark(drawing.current, view, picked);
  }, [view, picked]);

  const tapped = (event: MouseEvent<HTMLDivElement>) => {
    if (placed === null) return;
    const { left, top } = event.currentTarget.getBoundingClientRect();
    onPick(boxAt(placed, { x: event.clientX - left - EDGE, y: event.clientY - top - EDGE }));
  };
  return (
    <div ref={place} className={styles.drawing} role="img" aria-label={view.says} onClick={tapped}>
      <div id={TAKEN_ID} hidden />
      <div ref={canvas} className={styles.canvas} aria-hidden="true" />
    </div>
  );
}

/** What is picked keeps its strength with the parts next to it, and the rest steps back. */
function mark(drawing: Core, view: View, picked: string | null): void {
  const near = new Set([picked, ...(view.parts.find(({ id }) => id === picked)?.near ?? [])]);
  drawing.batch(() => {
    drawing.nodes('[kind = "part"]').forEach((node) => {
      const id: unknown = node.data("of");
      node.toggleClass("picked", id === picked);
      node.toggleClass("away", picked !== null && !near.has(id as string));
    });
  });
}

function useWidth(place: { readonly current: HTMLElement | null }): number {
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const element = place.current;
    if (element === null) return undefined;
    const look = () => setWidth(Math.floor(element.clientWidth));
    look();
    const seen = new ResizeObserver(look);
    seen.observe(element);
    return () => seen.disconnect();
  }, [place]);
  return width;
}

const TINTS = [styles.first, styles.second, styles.third];

/** The same parts, for a screen reader, for the keyboard, and for a view too full to tap. */
function Parts({ view, picked, onPick, where }: PickProps & { readonly where: Where }) {
  const count = view.parts.length || view.folded.length;
  const At = headingAt(useAround().depth + 2);
  const groups = useMemo(
    () => view.groups.map((group) => ({ ...group, parts: view.parts.filter((part) => part.group === group.id) })),
    [view],
  );
  return (
    <details open={count <= SHORT_LIST}>
      <summary className={styles.summary}>{WORDS.asList(count)}</summary>
      {view.folded.length > 0 && (
        <ul className={styles.parts}>
          {view.folded.map(({ group, says }) => (
            <li key={group}>
              <button type="button" className={styles.part} onClick={() => onPick(group)}>
                {says}
              </button>
            </li>
          ))}
        </ul>
      )}
      {groups
        .filter(({ parts }) => parts.length > 0)
        .map(({ id, title, tint, parts }) => (
          <section key={id}>
            <At className={`${styles.group} ${TINTS[(tint - 1) % TINTS.length]}`}>{title}</At>
            <ul className={styles.parts}>
              {parts.map((part) => (
                <li key={part.id}>
                  <button type="button" className={styles.part} aria-pressed={part.id === picked} onClick={() => onPick(part.id)}>
                    {part.title}{" "}
                    <span className={styles.small}>{part.says}</span>
                  </button>
                  {part.id === picked && (
                    <To to={pageOf(where, part)} className={`${styles.open} ${styles.inList}`}>
                      {WORDS.openPage}
                    </To>
                  )}
                </li>
              ))}
            </ul>
          </section>
        ))}
    </details>
  );
}
