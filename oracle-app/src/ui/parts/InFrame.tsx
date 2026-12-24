"use client";

import { useEffect, useRef } from "react";
import { lookOfPage, onNewLook } from "../../adapters/look";
import { DRAWING, type DrawingFault, type DrawnSize, saidBy } from "../../entities/drawing";
import type { Cancel } from "../../use-cases/ports";
import { BASE_PATH } from "../base-path";
import { DRAWING_FRAME } from "../generated/frame";
import { COLOURS } from "../generated/look";
import { useHost } from "../host";
import styles from "./InFrame.module.css";

interface InFrameProps {
  readonly source: string;
  readonly title: string;
  readonly onDrawn: (size: DrawnSize) => void;
  readonly onFault: (fault: DrawingFault) => void;
}

/** The look as the frame takes it (`scripts/frame/inside.js`): what is posted holds values alone. */
function drawingLook() {
  const { dark, colour, pixels } = lookOfPage();
  return {
    dark,
    colours: Object.fromEntries(COLOURS.map((name) => [name, colour(name)])),
    size: `${pixels("type-row-least")}px`,
  };
}

/**
 * The frame Mermaid runs in, a Proxy for it (docs/guidelines/patterns,
 * gof.proxy): the page speaks to this and never to the library.
 *
 * What is drawn may be hostile. `sandbox` gives the frame an origin of its own
 * and its policy no network; one end of a channel is all it gets of the page.
 */
export function InFrame({ source, title, onDrawn, onFault }: InFrameProps) {
  const frame = useRef<HTMLIFrameElement>(null);
  const { clock } = useHost();
  // The latest, without drawing again because a caller made a new function.
  const tell = useRef({ onDrawn, onFault });
  useEffect(() => {
    tell.current = { onDrawn, onFault };
  });

  useEffect(() => {
    const element = frame.current;
    if (element === null) return undefined;
    let channel: MessageChannel | null = null;
    let late: Cancel | null = null;

    const draw = () => {
      late?.();
      late = clock.after(DRAWING.patience, () => tell.current.onFault("slow"));
      channel?.port1.postMessage({ source, look: drawingLook() });
    };
    const loaded = () => {
      // A second page in the frame is not ours: the drawing led it away.
      if (channel !== null) return tell.current.onFault("unreadable");
      channel = new MessageChannel();
      channel.port1.onmessage = ({ data }) => {
        late?.();
        const said = saidBy(data);
        if (said === "unreadable") tell.current.onFault(said);
        else tell.current.onDrawn(said);
      };
      // To any origin: the frame has none that could be named.
      element.contentWindow?.postMessage(null, "*", [channel.port2]);
      draw();
    };
    element.addEventListener("load", loaded);
    // Set here and not in the markup, so no frame loads before it is listened to.
    element.src = `${BASE_PATH}/${DRAWING_FRAME}`;
    const leave = onNewLook(draw);
    return () => {
      leave();
      late?.();
      element.removeEventListener("load", loaded);
      channel?.port1.close();
    };
  }, [source, clock]);

  return <iframe ref={frame} className={styles.frame} title={title} sandbox="allow-scripts" tabIndex={-1} />;
}
