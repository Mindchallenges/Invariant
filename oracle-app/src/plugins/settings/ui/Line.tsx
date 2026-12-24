import { useRef, useState } from "react";
import { Button, Heard } from "../../../sdk";
import { copy } from "../adapters/clipboard";
import styles from "./Line.module.css";
import { WORDS } from "./words";

interface LineProps {
  /** What it does, where it is one of several. */
  readonly name?: string;
  readonly line: string;
}

/** A line to run at the Mac, and a button that copies it. */
export function Line({ name, line }: LineProps) {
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
        {line}
      </code>
      <div className={styles.foot}>
        <Button onClick={() => void take()}>
          {WORDS.copy}
          {name !== undefined && <Heard>: {name}</Heard>}
        </Button>
        <p role="status">{came !== null && WORDS[came]}</p>
      </div>
    </div>
  );
}
