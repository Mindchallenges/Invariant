"use client";

import { useEffect, useState } from "react";
import { Button, Sheet, useHasScreen, useHost } from "../../../sdk";
import { type Attached as Thing, type Question, getQuestionsIdFilesFile } from "../entities/contract";
import { addressOfFile } from "../entities/question";
import styles from "./Attached.module.css";
import { othersOf } from "./Choices";
import { Part } from "./Part";
import { Whole } from "./Whole";
import { WORDS } from "./words";

/** What the question shows, a button a thing. A picture that stands in a choice
 * is opened there, and beside every other. */
export function Attached({ question }: { question: Question }) {
  const [shown, setShown] = useState<Thing | null>(null);
  const inChoices = new Set(question.choices.map((choice) => choice.picture));
  const things = question.attached.filter((one) => !inChoices.has(one.file));
  if (things.length === 0) return null;
  const close = () => setShown(null);
  return (
    <Part title={WORDS.attached}>
      <div className={styles.things}>
        {things.map((one) => (
          <Button key={`${one.file} ${one.caption}`} onClick={() => setShown(one)}>
            {WORDS.open(one.caption)}
          </Button>
        ))}
      </div>
      {shown?.kind === "picture" && (
        <Whole
          first={{ address: addressOfFile(question.id, shown.file), caption: shown.caption }}
          others={othersOf(question, shown.file)}
          onClose={close}
        />
      )}
      {shown !== null && shown.kind !== "picture" && <Text question={question} thing={shown} onClose={close} />}
    </Part>
  );
}

/** A text as it was written, never as markup. A page has its place in the
 * Library too, where it may have changed since; not where the app has none. */
function Text({ question, thing, onClose }: { question: Question; thing: Thing; onClose: () => void }) {
  const { navigation, files } = useHost();
  const hasLibrary = useHasScreen("page");
  const [text, setText] = useState<string | null | undefined>(undefined);
  const { id } = question;
  const { file } = thing;
  useEffect(() => {
    let isHere = true;
    void files.read(getQuestionsIdFilesFile, { parts: { id, file } }).then(async (answer) => {
      const read = answer.ok ? await answer.data.text() : null;
      if (isHere) setText(read);
    });
    return () => void (isHere = false);
  }, [files, id, file]);
  const { page, section } = thing;
  const place = { project: question.project, ...(section !== null && { place: section }) };
  return (
    <Sheet over={WORDS.attached} title={thing.caption} onClose={onClose}>
      {page !== null && (
        <>
          <p className={styles.dim}>{WORDS.asItWas}</p>
          {hasLibrary && <Button onClick={() => navigation.go("page", { ...place, page })}>{WORDS.library}</Button>}
        </>
      )}
      {typeof text === "string" ? (
        <pre className={styles.text} lang={question.speaking.language} tabIndex={0} role="region" aria-label={thing.caption}>
          {text}
        </pre>
      ) : (
        <p role="status">{text === null ? WORDS.noText : WORDS.readingText}</p>
      )}
    </Sheet>
  );
}
