"use client";

import { Button, Sheet, useHost, useNow } from "../../../sdk";
import type { Asked } from "../entities/contract";
import type { Allowing, AllowingState } from "../use-cases/allowing";
import styles from "./AllowSheet.module.css";
import { AskedLine } from "./Permission";
import { WORDS, wordsOfUnsent } from "./words";

interface AllowSheetProps {
  readonly allowing: Allowing;
  readonly state: AllowingState;
  /** Whose conversation it is. */
  readonly over: string;
}

/** One choice of a permission: what exactly it does, and only then the yes. */
export function AllowSheet({ allowing, state, over }: AllowSheetProps) {
  const now = useNow(useHost().clock);
  if (state.step === "none") return null;
  const asked = state.step === "asked" || state.step === "sending" ? state.asked : null;
  const isOver = asked !== null && now >= asked.expires * 1000;
  return (
    <Sheet over={over} title={asked?.title ?? state.choice.says} onClose={allowing.close}>
      {asked !== null && <What asked={asked} />}
      <div role="status" className={styles.said}>
        {state.step === "asking" && <p>{WORDS.asking}</p>}
        {state.step === "stopped" && <p className={styles.bad}>{wordsOfUnsent(state.why)}</p>}
        {state.step === "sending" && state.unsure && <p>{WORDS.unsureSent}</p>}
        {isOver && state.step === "asked" && <p>{WORDS.over}</p>}
      </div>
      <div className={styles.buttons}>
        {asked !== null && !isOver && (
          <Button main disabled={state.step === "sending"} onClick={() => void allowing.allow()}>
            {asked.run}
          </Button>
        )}
        {(isOver || state.step === "stopped") && <Button onClick={() => void allowing.askAgain()}>{WORDS.lookAgain}</Button>}
        <Button onClick={allowing.close}>{WORDS.goBack}</Button>
      </div>
    </Sheet>
  );
}

const What = ({ asked: { says, line, adds, kept } }: { asked: Asked }) => (
  <div className={styles.what}>
    <p>{says}</p>
    <p>{WORDS.itAsks}</p>
    <AskedLine line={line} />
    {adds !== null && (
      <>
        <p>{WORDS.itAdds}</p>
        <AskedLine line={adds} />
      </>
    )}
    {kept !== null && <p>{kept}</p>}
  </div>
);
