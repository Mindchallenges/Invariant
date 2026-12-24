"use client";

import { useState } from "react";
import { Button, FullScreen, Select } from "../../../sdk";
import styles from "./Whole.module.css";
import { WORDS } from "./words";

export interface Shown {
  readonly address: string;
  readonly caption: string;
}

interface WholeProps {
  readonly first: Shown;
  readonly others: readonly Shown[];
  readonly onClose: () => void;
}

/** A picture over the whole screen, alone or beside another to compare. */
export function Whole({ first, others, onClose }: WholeProps) {
  const [beside, setBeside] = useState("");
  const [isLarge, setLarge] = useState(false);
  const second = others.find((one) => one.address === beside);
  const tools = (
    <>
      <Button onClick={() => setLarge(!isLarge)}>{isLarge ? WORDS.smaller : WORDS.larger}</Button>
      {others.length > 0 && (
        <Select beside label={WORDS.beside} value={beside} onChange={setBeside}>
          <option value="">{WORDS.nothingBeside}</option>
          {others.map(({ address, caption }) => (
            <option key={address} value={address}>
              {caption}
            </option>
          ))}
        </Select>
      )}
    </>
  );
  return (
    <FullScreen name={first.caption} onClose={onClose} tools={tools}>
      <div className={second === undefined ? styles.one : styles.two}>
        {[first, ...(second === undefined ? [] : [second])].map((one) => (
          <Picture key={one.address} shown={one} isLarge={isLarge} />
        ))}
      </div>
    </FullScreen>
  );
}

function Picture({ shown: { address, caption }, isLarge }: { shown: Shown; isLarge: boolean }) {
  const [isGone, setGone] = useState(false);
  return (
    <figure className={styles.figure}>
      <figcaption>{caption}</figcaption>
      {isGone ? (
        <p role="status">{WORDS.noPicture}</p>
      ) : (
        <div className={styles.place} tabIndex={0} role="region" aria-label={caption}>
          <img src={address} alt={caption} className={isLarge ? styles.large : styles.fit} onError={() => setGone(true)} />
        </div>
      )}
    </figure>
  );
}
