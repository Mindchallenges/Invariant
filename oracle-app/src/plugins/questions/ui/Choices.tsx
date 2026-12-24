"use client";

import { useRef, useState } from "react";
import { Button, Choice, Choices as Group } from "../../../sdk";
import type { Attached, Question } from "../entities/contract";
import { addressOfFile } from "../entities/question";
import styles from "./Choices.module.css";
import { Whole } from "./Whole";
import { WORDS } from "./words";

interface ChoicesProps {
  readonly question: Question;
  readonly picked: readonly number[];
  readonly onPick: (picked: readonly number[]) => void;
}

/** A card a choice: what it leads to, why it is recommended, and its picture, which opens. */
export function Choices({ question, picked, onPick }: ChoicesProps) {
  const cards = useRef<HTMLDivElement>(null);
  const [shown, setShown] = useState<Attached | null>(null);
  const { choices, many, attached, speaking } = question;
  if (choices.length === 0) return null;
  const pictureOf = (file: string | null) => attached.find((one) => one.kind === "picture" && one.file === file);
  return (
    <>
      <div ref={cards}>
        <Group
          question={many ? WORDS.choices : WORDS.choice}
          hint={many ? WORDS.severalMay : undefined}
          many={many}
          picked={picked.map(String)}
          onPick={(values) => onPick(values.map(Number))}
        >
          {choices.map(({ number, title, leads_to, picture, why, signs }) => {
            const its = pictureOf(picture);
            const named = <span lang={speaking.language}>{title}</span>;
            return (
              <Choice
                key={number}
                value={String(number)}
                title={named}
                inside={its && <Picture id={question.id} picture={its} onShow={() => setShown(its)} />}
              >
                <p lang={speaking.language}>{leads_to}</p>
                {why !== null && (
                  <p className={styles.why}>
                    {WORDS.recommends} <span lang={speaking.language}>{why}</span>
                  </p>
                )}
                {signs !== null && <p className={styles.dim}>{signs}</p>}
              </Choice>
            );
          })}
        </Group>
      </div>
      {!many && picked.length > 0 && (
        <div>
          <Button
            onClick={() => {
              onPick([]);
              cards.current?.querySelector("input")?.focus();
            }}
          >
            {WORDS.noChoice}
          </Button>
        </div>
      )}
      {shown !== null && (
        <Whole
          first={{ address: addressOfFile(question.id, shown.file), caption: shown.caption }}
          others={othersOf(question, shown.file)}
          onClose={() => setShown(null)}
        />
      )}
    </>
  );
}

/** Every other picture of the question, to be looked at beside one. */
export const othersOf = ({ id, attached }: Question, file: string) =>
  attached
    .filter((one) => one.kind === "picture" && one.file !== file)
    .map((one) => ({ address: addressOfFile(id, one.file), caption: one.caption }));

function Picture({ id, picture, onShow }: { id: string; picture: Attached; onShow: () => void }) {
  return (
    <button type="button" className={styles.picture} aria-label={WORDS.wholeOf(picture.caption)} onClick={onShow}>
      <img
        alt=""
        src={addressOfFile(id, picture.file)}
        width={picture.width ?? undefined}
        height={picture.height ?? undefined}
        className={styles.image}
      />
      <span aria-hidden="true" className={styles.whole}>
        {WORDS.whole}
      </span>
    </button>
  );
}
