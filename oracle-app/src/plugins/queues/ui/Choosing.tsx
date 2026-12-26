import { type ReactNode, useId, useState } from "react";
import { Button, Choice, Choices, Warning } from "../../../sdk";
import type { Adding, TaskPick, TaskPicks } from "../entities/contract";
import type { Picked, Wanted } from "../entities/wanted";
import type { AddingOne } from "../use-cases/adding";
import styles from "./Choosing.module.css";
import { Lock } from "./Lock";
import { WORDS } from "./words";

const SAID = WORDS.adding;

/** What the choices of an underlined word are given. */
export interface ChooserProps {
  readonly data: Adding;
  readonly wanted: Wanted;
  readonly adding: Pick<AddingOne, "pick" | "move">;
  /** Back to the sheet, with what was taken or without it. */
  readonly onBack: () => void;
}

interface ChoosingProps {
  readonly children: ReactNode;
  readonly take?: string;
  /** Takes what is picked; null while there is nothing to take. */
  readonly onTake: (() => void) | null;
  readonly onBack: () => void;
  /** What is picked, where it says something of the passkey. */
  readonly picked?: Pick<TaskPick, "locked" | "warning"> | undefined;
}

/** The choices of one word in the sheet's place, with their two buttons. Nothing is taken by picking alone. */
export function Choosing({ children, take = SAID.take, onTake, onBack, picked }: ChoosingProps) {
  const [reason, careful] = [useId(), useId()];
  const { locked = false, warning = null } = picked ?? {};
  return (
    <>
      {children}
      <div role="status" className={styles.said}>
        {locked && (
          <p id={reason} className={styles.locked}>
            <Lock says={null} />
            <span>{SAID.locked}</span>
          </p>
        )}
      </div>
      {warning !== null && <Warning id={careful} says={warning} />}
      <div className={styles.buttons}>
        <Button
          main
          disabled={onTake === null}
          aria-describedby={`${careful} ${reason}`}
          onClick={() => {
            onTake?.();
            onBack();
          }}
        >
          {take}
        </Button>
        <Button onClick={onBack}>{SAID.goBack}</Button>
      </div>
    </>
  );
}

interface PickListProps {
  readonly of: TaskPicks;
  readonly was: Picked | null;
  readonly onTake: (picked: Picked | null) => void;
  readonly onBack: () => void;
}

/** A value as its ring has it. The project's own is a choice with no value. */
const ringOf = (value: string | null) => value ?? "";

/** The routes, the models or the efforts a task can have. */
export function PickList({ of: { says, picks }, was, onTake, onBack }: PickListProps) {
  const [ring, setRing] = useState(ringOf(was?.value ?? null));
  const picked = picks.find(({ value }) => ringOf(value) === ring);
  return (
    <Choosing onTake={picked === undefined ? null : () => onTake(picked.value === null ? null : picked)} onBack={onBack} picked={picked}>
      <Choices rows question={says} picked={[ring]} onPick={([one]) => setRing(one ?? "")}>
        {picks.map(({ value, says: name, more, locked }) => (
          <Choice key={ringOf(value)} value={ringOf(value)} title={name} mark={locked ? <Lock says={SAID.lock} /> : undefined}>
            {more ?? undefined}
          </Choice>
        ))}
      </Choices>
    </Choosing>
  );
}

/** Every project by its name. One that cannot be read says so and has no ring. */
export function ProjectList({ data, wanted, adding, onBack }: ChooserProps) {
  const [picked, setPicked] = useState(wanted.project);
  const canTake = data.projects.some(({ key, unread }) => key === picked && unread === null);
  return (
    <Choosing onTake={canTake ? () => adding.move(picked) : null} onBack={onBack}>
      <Choices rows question={SAID.otherProject} picked={[picked]} onPick={([key]) => setPicked(key ?? picked)}>
        {data.projects.map(({ key, name, unread }) =>
          unread === null ? (
            <Choice key={key} value={key} title={name} />
          ) : (
            <p key={key} className={styles.closed}>
              <span>{name}</span> <span className={styles.why}>{unread}</span>
            </p>
          ),
        )}
      </Choices>
    </Choosing>
  );
}
