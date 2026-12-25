"use client";

import { useRef, useState } from "react";
import { copy } from "../../adapters/clipboard";
import { WORDS } from "../words";
import { Button } from "./Button";
import { Exact } from "./Exact";
import { Heard } from "./Heard";
import styles from "./Line.module.css";

interface LineProps {
  /** What it does, where it is one of several. */
  readonly name?: string;
  readonly line: string;
  /** What its button says, where "Copy" is too little. */
  readonly button?: string;
}

/** A line to run at the Mac, and a button that copies it. */
export function Line({ name, line, button = WORDS.line.copy }: LineProps) {
  const code = useRef<HTMLElement>(null);
  const [came, setCame] = useState<"copied" | "marked" | null>(null);
  const take = async () => {
    const isCopied = await copy(line);
    if (!isCopied && code.current !== null) window.getSelection()?.selectAllChildren(code.current);
    setCame(isCopied ? "copied" : "marked");
  };
  return (
    <div className={styles.whole}>
      {name !== undefined && <p className={styles.name}>{name}</p>}
      <code ref={code} className={styles.line}>
        <Exact>{line}</Exact>
      </code>
      <div className={styles.foot}>
        <Button onClick={() => void take()}>
          {button}
          {name !== undefined && <Heard>: {name}</Heard>}
        </Button>
        <p role="status">{came !== null && WORDS.line[came]}</p>
      </div>
    </div>
  );
}
