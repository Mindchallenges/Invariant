import { useId, useState } from "react";
import { Button, Choice, Choices } from "../../../sdk";
import type { NewTalk } from "../entities/contract";
import type { WantedTalk } from "../entities/wanted-talk";
import { Lock } from "./Lock";
import styles from "./PickModel.module.css";
import { WORDS } from "./words";

const SAID = WORDS.opening;

interface PickModelProps {
  readonly data: NewTalk;
  readonly was: WantedTalk["model"];
  readonly onTake: (model: WantedTalk["model"]) => void;
  /** Back to the sheet, with what was taken or without it. */
  readonly onBack: () => void;
}

/** A value as its ring has it. The project's own is a choice with no value. */
const ringOf = (value: string | null) => value ?? "";

/** The models a new conversation can have, in the sheet's place. Nothing is taken by picking alone. */
export function PickModel({ data: { model_says, models }, was, onTake, onBack }: PickModelProps) {
  const reason = useId();
  const [ring, setRing] = useState(ringOf(was?.value ?? null));
  const picked = models.find(({ value }) => ringOf(value) === ring);
  return (
    <>
      <Choices rows question={model_says} picked={[ring]} onPick={([one]) => setRing(one ?? "")}>
        {models.map(({ value, says, more, locked }) => (
          <Choice key={ringOf(value)} value={ringOf(value)} title={says} mark={locked ? <Lock says={SAID.lock} /> : undefined}>
            {more ?? undefined}
          </Choice>
        ))}
      </Choices>
      <div id={reason} role="status" className={styles.said}>
        {picked?.locked === true && (
          <p className={styles.locked}>
            <Lock says={null} />
            <span>{SAID.locked}</span>
          </p>
        )}
      </div>
      <div className={styles.buttons}>
        <Button
          main
          disabled={picked === undefined}
          aria-describedby={reason}
          onClick={() => {
            if (picked !== undefined) onTake(picked.value === null ? null : { value: picked.value, says: picked.says });
            onBack();
          }}
        >
          {SAID.take}
        </Button>
        <Button onClick={onBack}>{SAID.goBack}</Button>
      </div>
    </>
  );
}
