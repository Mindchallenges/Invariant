"use client";

import type { ComponentType } from "react";
import { DrawingFrame } from "../../../../sdk";
import { WORDS } from "../words";
import { usePicture } from "./Picture";
import { useAround } from "./Tree";
import type { DrawProps } from "./kinds";
import styles from "./tree.module.css";

/** What a drawing is called, for who cannot see it: the section it stands in. */
const useTitle = () => {
  const { section } = useAround();
  return section === "" ? WORDS.drawing : `${WORDS.drawing}: ${section}`;
};

/** Drawn in the browser, in the host's own frame. */
function Mermaid({ shown }: DrawProps) {
  return <DrawingFrame source={shown.node.text ?? ""} title={useTitle()} />;
}

/**
 * Drawn by the build, once for a light page and once for a dark one, at twice its
 * size. Where it was not drawn, its text stands here and why.
 */
function Built({ shown: { node } }: DrawProps) {
  const address = usePicture();
  const title = useTitle();
  const { image, dark, undrawn } = node.has;
  if (image === undefined) {
    return (
      <figure className={styles.figure}>
        <figcaption className={styles.why}>
          {WORDS.notDrawn} {WORDS.undrawn[undrawn ?? ""]}
        </figcaption>
        <pre className={`${styles.code} ${styles.wide}`} tabIndex={0} role="region" aria-label={title}>
          {node.text}
        </pre>
      </figure>
    );
  }
  return (
    <div className={styles.wide} tabIndex={0} role="region" aria-label={title}>
      <picture>
        {dark !== undefined && <source media="(prefers-color-scheme: dark)" srcSet={`${address(dark)} 2x`} />}
        <img className={styles.drawn} src={address(image)} srcSet={`${address(image)} 2x`} alt={title} loading="lazy" decoding="async" />
      </picture>
    </div>
  );
}

const BY_LANGUAGE: Readonly<Record<string, ComponentType<DrawProps>>> = { mermaid: Mermaid };

export function Diagram({ shown }: DrawProps) {
  const language = shown.node.has["language"] ?? "";
  const By = Object.hasOwn(BY_LANGUAGE, language) ? (BY_LANGUAGE[language] ?? Built) : Built;
  return <By shown={shown} />;
}
