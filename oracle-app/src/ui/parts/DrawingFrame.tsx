"use client";

import { useEffect, useRef, useState } from "react";
import { type DrawingFault, type DrawnSize, isTooLong } from "../../entities/drawing";
import { useDrawings } from "../host";
import { WORDS, wordsOfFault } from "../words";
import styles from "./DrawingFrame.module.css";
import { FullScreen } from "./FullScreen";
import { InFrame } from "./InFrame";

const SAID = WORDS.drawing;

interface DrawingFrameProps {
  readonly source: string;
  /** What it shows, for who cannot see it. */
  readonly title: string;
}

/**
 * A Mermaid drawing where it stands in a text (ADR-045 I21): drawn when it
 * comes near the screen, larger on a tap, and its source where it cannot be
 * drawn.
 */
export function DrawingFrame({ source, title }: DrawingFrameProps) {
  const [fault, setFault] = useState<DrawingFault | null>(isTooLong(source) ? "long" : null);
  const [size, setSize] = useState<DrawnSize | null>(null);
  const [larger, setLarger] = useState(false);
  const { place, has } = usePlace(fault === null);
  useSize(place, size);

  if (fault !== null) return <AsText source={source} fault={fault} />;
  return (
    <div ref={place} className={styles.place}>
      {has && <InFrame source={source} title={title} onDrawn={setSize} onFault={setFault} />}
      {size !== null && (
        <button type="button" className={styles.over} aria-label={SAID.larger} onClick={() => setLarger(true)} />
      )}
      {larger && <Whole source={source} title={title} onClose={() => setLarger(false)} />}
    </div>
  );
}

/** A frame's place among the few there are, asked for while the drawing is near. */
function usePlace(drawn: boolean) {
  const drawings = useDrawings();
  const place = useRef<HTMLDivElement>(null);
  const [has, setHas] = useState(false);
  useEffect(() => {
    if (!drawn || place.current === null) return undefined;
    const mine = drawings.enter(setHas);
    const near = new IntersectionObserver(
      (seen) => mine.want(seen.some((one) => one.isIntersecting)),
      { rootMargin: "100% 0%" },
    );
    near.observe(place.current);
    return () => {
      near.disconnect();
      mine.leave();
    };
  }, [drawings, drawn]);
  return { place, has };
}

/**
 * Gives the place the drawing's own shape, no wider than its text. It stays when
 * the frame goes, so nothing below it moves. Set on the element: the page's
 * policy allows no style in markup.
 */
function useSize(place: { readonly current: HTMLDivElement | null }, size: DrawnSize | null) {
  useEffect(() => {
    if (size === null) return;
    place.current?.style.setProperty("aspect-ratio", `${size.width} / ${size.height}`);
    place.current?.style.setProperty("max-width", `${size.width}px`);
  }, [place, size]);
}

/** Over the whole screen, at its own size, to be moved about with a finger. */
function Whole({ source, title, onClose }: DrawingFrameProps & { readonly onClose: () => void }) {
  const place = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState<DrawnSize | null>(null);
  useEffect(() => {
    if (size === null) return;
    place.current?.style.setProperty("width", `${size.width}px`);
    place.current?.style.setProperty("height", `${size.height}px`);
  }, [size]);
  return (
    <FullScreen name={SAID.whole} onClose={onClose}>
      <div className={styles.around} tabIndex={0} role="region" aria-label={title}>
        <div ref={place} className={styles.wide}>
          <InFrame source={source} title={title} onDrawn={setSize} onFault={onClose} />
        </div>
      </div>
    </FullScreen>
  );
}

function AsText({ source, fault }: { source: string; fault: DrawingFault }) {
  return (
    <figure className={styles.text}>
      <figcaption>
        {SAID.cannot} {wordsOfFault(fault)}
      </figcaption>
      <pre className={styles.source} tabIndex={0}>
        {source}
      </pre>
    </figure>
  );
}
