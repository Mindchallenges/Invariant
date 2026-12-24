import { Ago, Button, Line, Step, usePasskey } from "../../../sdk";
import type { NewKey, Signers } from "../entities/contract";
import type { SignersDesk } from "./desk";
import styles from "./SignersScreen.module.css";
import parts from "./parts.module.css";
import { WORDS, wordsOfUnapproved } from "./words";

const SAID = WORDS.signers;

/** What is asked here, those that wait for a yes, each in a block of its own, and what was done last. */
export function Waiting({ signers: { says, waiting }, desk }: { signers: Signers; desk: SignersDesk }) {
  const { last } = desk.said;
  return (
    // Named by what was done: the button for it is gone then, and a new one that comes in moves nobody.
    <Step name={last === null ? "" : `${last.what} ${last.key.pending}`}>
      <p className={styles.says}>{says}</p>
      <div role="status" className={parts.said}>
        {last !== null && <p>{last.what === "approve" ? SAID.approved(last.key.device) : SAID.refused}</p>}
      </div>
      {waiting.map((key) => (
        <Newcomer key={key.pending} one={key} desk={desk} />
      ))}
    </Step>
  );
}

function Newcomer({ one, desk: { ring, said } }: { one: NewKey; desk: SignersDesk }) {
  const passkey = usePasskey();
  const { name, device, at, ask, line, pending } = one;
  const { doing, unsure, fault } = said;
  const isMine = doing?.key.pending === pending;
  const waits = doing !== null;
  return (
    <section className={parts.block} aria-label={SAID.wants(name)}>
      <p>
        <strong>{SAID.wants(name)}</strong> {device === null ? `${SAID.made} ` : `${device}, `}
        <Ago since={at} />. {SAID.ifNotYours}
      </p>
      <div role="status" className={parts.said}>
        {isMine && unsure && <p className={parts.bad}>{WORDS.unsure}</p>}
        {fault?.pending === pending && <p className={parts.bad}>{wordsOfUnapproved(fault.why)}</p>}
      </div>
      {ask !== null && passkey.can() ? (
        <Button main disabled={waits} onClick={() => void ring.approve(one)}>
          {isMine && doing.what === "approve" ? WORDS.wait : SAID.approve}
        </Button>
      ) : (
        <>
          <p>{SAID.atTheMac}</p>
          <Line line={line} button={WORDS.copy} />
        </>
      )}
      <Button disabled={waits} onClick={() => void ring.refuse(one)}>
        {SAID.refuse}
      </Button>
    </section>
  );
}
