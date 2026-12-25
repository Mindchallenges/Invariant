"use client";

import { useState } from "react";
import { Ago, Button, Heard, ScreenFrame, ScreenHead, Technical, usePasskey, wordsOfProblem } from "../../../sdk";
import type { Signers, SigningKey } from "../entities/contract";
import { holdersOf } from "../entities/keys";
import { MakeSheet } from "./MakeSheet";
import { RemoveSheet } from "./RemoveSheet";
import styles from "./SignersScreen.module.css";
import { Waiting } from "./Waiting";
import { type SignersDesk, useSigners } from "./desk";
import parts from "./parts.module.css";
import { WORDS, nameOf } from "./words";

const SAID = WORDS.signers;

/** The passkeys that sign for the user, and one that wants to (board 20). */
export function SignersScreen() {
  const desk = useSigners();
  const { data, problem } = desk.read;
  return (
    <ScreenFrame back={{ screen: "settings", words: WORDS.settings }}>
      <div className={styles.screen}>
        <ScreenHead title={SAID.title} />
        {data === null ? (
          <p role="status">{problem === null ? WORDS.reading : wordsOfProblem(problem)}</p>
        ) : (
          <Whole signers={data} desk={desk} />
        )}
      </div>
    </ScreenFrame>
  );
}

function Whole({ signers, desk }: { signers: Signers; desk: SignersDesk }) {
  const [isMaking, setMaking] = useState(false);
  const [removed, setRemoved] = useState<SigningKey | null>(null);
  const { here, keys, technical } = signers;
  return (
    <>
      <Waiting signers={signers} desk={desk} />
      {holdersOf(keys).map(({ name, keys: theirs }) => (
        <section key={name} className={parts.block} aria-label={name}>
          <h3 className={styles.name}>{name}</h3>
          <ul className={styles.keys}>
            {theirs.map((key) => (
              <Key key={key.signer} signing={key} onRemove={keys.length > 1 ? () => setRemoved(key) : null} />
            ))}
          </ul>
        </section>
      ))}
      {keys.length === 1 && <p className={parts.dim}>{SAID.onlyOne}</p>}
      <p className={parts.dim}>{SAID.kept}</p>
      <Make here={here} onMake={() => setMaking(true)} />
      <Technical details={technical} />
      {isMaking && <MakeSheet signers={signers} newest={desk.signers} onClose={() => setMaking(false)} />}
      {removed !== null && (
        <RemoveSheet key={removed.signer} signing={removed} keys={keys} newest={desk.signers} onClose={() => setRemoved(null)} />
      )}
    </>
  );
}

/** @param onRemove null for the only one there is */
function Key({ signing, onRemove }: { signing: SigningKey; onRemove: (() => void) | null }) {
  const { here, added, last, devices } = signing;
  // Two that no device is known of would sound the same.
  const which = devices.length === 0 ? `${nameOf(signing)}, added on ${added}` : nameOf(signing);
  return (
    <li className={styles.key}>
      <div className={styles.which}>
        <p className={styles.device}>{nameOf(signing)}</p>
        <p className={parts.dim}>
          {here && `${SAID.here} `}
          {SAID.added(added)}
          {last !== null && (
            <>
              {" "}
              {SAID.last} <Ago since={last} />.
            </>
          )}
        </p>
      </div>
      {onRemove !== null && (
        <div className={styles.act}>
          <Button onClick={onRemove}>
            {SAID.remove}
            <Heard>: {which}</Heard>
          </Button>
        </div>
      )}
    </li>
  );
}

/** Making one here, or why this device cannot. */
function Make({ here, onMake }: { here: Signers["here"]; onMake: () => void }) {
  const passkey = usePasskey();
  if (!here.can || !passkey.can()) return <p>{here.why_not ?? WORDS.noPasskeys}</p>;
  return (
    <div>
      <Button onClick={onMake}>{SAID.make}</Button>
    </div>
  );
}
