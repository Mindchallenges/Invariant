"use client";

import { Button, Field, Row, useActions } from "../../../sdk";
import type { Finding, Landing } from "../entities/contract";
import styles from "./Inspections.module.css";
import { WORDS } from "./words";

interface FindingProps {
  readonly finding: Finding;
  readonly landing: Pick<Landing, "sends" | "most">;
  /** Why the user disagrees with it, as far as it is typed. */
  readonly said: string;
  readonly onSay: (words: string) => void;
}

/** One finding. What did not pass stands open; any other opens in place. */
export function FindingRow(props: FindingProps) {
  const { title, says, stands } = props.finding;
  if (stands !== "fail") {
    return (
      <Row title={title} under={says ?? undefined} mark={WORDS.stands[stands]}>
        <Inside {...props} />
      </Row>
    );
  }
  return (
    <div className={styles.open}>
      <p className={styles.names}>
        <strong>{title}</strong> <span className={styles.bad}>{WORDS.stands[stands]}</span>
      </p>
      <Inside {...props} />
    </div>
  );
}

function Inside({ finding: { found, by, before, back, why_not: whyNot }, landing, said, onSay }: FindingProps) {
  return (
    <>
      <p>{found}</p>
      <p className={styles.dim}>{by}</p>
      {before !== null && <p className={styles.dim}>{before}</p>}
      {back === null ? <p className={styles.dim}>{whyNot}</p> : <Disagree back={back} landing={landing} said={said} onSay={onSay} />}
    </>
  );
}

/** Why the user disagrees, and the way to send it back. The host's sheet asks once more. */
function Disagree({ back, landing: { sends, most }, said, onSay }: Omit<FindingProps, "finding"> & { back: string }) {
  const actions = useActions();
  const note = said.trim();
  return (
    <form
      className={styles.disagree}
      onSubmit={(event) => {
        event.preventDefault();
        if (note !== "") void actions.ask(back, note);
      }}
    >
      <Field label={WORDS.disagree} hint={WORDS.letters(most)} value={said} onChange={onSay} most={most} />
      <Button submit disabled={note === ""}>
        {WORDS.send}
      </Button>
      <p className={styles.dim}>{sends}</p>
    </form>
  );
}
