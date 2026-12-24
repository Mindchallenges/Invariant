"use client";

import { type KeyboardEvent, type PointerEvent, type RefObject, useEffect, useRef, useState } from "react";
import { Button, Field, Select, Sheet } from "../../../sdk";
import { paint } from "../adapters/pictures";
import type { Question } from "../entities/contract";
import type { Added } from "../entities/draft";
import { type Marks, type Place, begun, extended, isDrawn, moved, undone, withWords } from "../entities/marks";
import type { Drawing } from "../use-cases/picture";
import type { Picture } from "../use-cases/ports";
import styles from "./DrawSheet.module.css";
import { useDrawing } from "./desk";
import shared from "./sheets.module.css";
import { WORDS, wordsOfPicture } from "./words";

const MOST_WORDS = 60;
/** How far an arrow key moves words, in parts of the picture. */
const STEP = 0.02;
const ARROWS: Record<string, Place> = {
  ArrowLeft: [-STEP, 0],
  ArrowRight: [STEP, 0],
  ArrowUp: [0, -STEP],
  ArrowDown: [0, STEP],
};

type Tool = "pen" | "text";

interface DrawSheetProps {
  readonly question: Question;
  readonly drawing: Drawing;
  /** The choices that are picked: the picture of one is the first to draw on. */
  readonly picked: readonly number[];
  readonly onAdd: (added: Added) => void;
  readonly onClose: () => void;
}

/** A photo, or a drawing on a picture of the agent's (board 16). */
export function DrawSheet({ question, drawing, picked, onAdd, onClose }: DrawSheetProps) {
  const { on, picture, marks, step, fault } = useDrawing(drawing);
  const [tool, setTool] = useState<Tool>("pen");
  const [words, setWords] = useState("");
  const paper = useRef<HTMLCanvasElement>(null);
  const pictures = question.attached.filter((one) => one.kind === "picture");
  useFirst(drawing, question, picked);
  const theirs = pictures.find((one) => one.file === on);
  const caption = theirs?.caption ?? WORDS.photo;
  const add = async () => {
    const added = await drawing.send();
    if (added === null) return;
    onAdd(added);
    onClose();
  };
  return (
    <Sheet over={overOf(on, theirs !== undefined, pictures.length > 0)} title={WORDS.drawTitle} onClose={onClose}>
      {on === null && pictures.length === 0 && <p className={shared.dim}>{WORDS.onNothing}</p>}
      {pictures.length > 1 && (
        <Select label={WORDS.which} value={theirs?.file ?? ""} onChange={(file) => void drawing.on({ file })}>
          {theirs === undefined && <option value="">{WORDS.photo}</option>}
          {pictures.map(({ file, caption: name }) => (
            <option key={file} value={file}>
              {name}
            </option>
          ))}
        </Select>
      )}
      {picture !== null && (
        <>
          <Paper place={paper} picture={picture} marks={marks} caption={caption} tool={tool} onDraw={drawing.draw} />
          <div className={styles.tools}>
            <Button pressed={tool === "pen"} onClick={() => setTool("pen")}>
              {WORDS.pen}
            </Button>
            <Button pressed={tool === "text"} onClick={() => setTool("text")}>
              {WORDS.text}
            </Button>
            <Button disabled={!isDrawn(marks)} onClick={() => drawing.draw(undone)}>
              {WORDS.undo}
            </Button>
          </div>
          <p className={shared.dim}>{tool === "pen" ? WORDS.penHint : WORDS.textHint}</p>
          {tool === "text" && (
            <div className={shared.steps}>
              <Field label={WORDS.wordsOnIt} most={MOST_WORDS} value={words} onChange={setWords} />
              <Button
                disabled={words.trim() === ""}
                onClick={() => {
                  drawing.draw((now) => withWords(now, words));
                  setWords("");
                  // The arrow keys move them from here.
                  paper.current?.focus();
                }}
              >
                {WORDS.putThere}
              </Button>
            </div>
          )}
        </>
      )}
      <TakePhoto isAnother={on === "photo"} onTake={(photo) => void drawing.take(photo)} />
      <div role="status" className={shared.said}>
        {step === "opening" && <p>{WORDS.opening}</p>}
        {step === "sending" && <p>{WORDS.adding}</p>}
        {fault !== null && <p className={shared.bad}>{wordsOfPicture(fault)}</p>}
      </div>
      <div className={shared.steps}>
        <Button main disabled={!drawing.canSend() && step !== "sending"} onClick={() => void add()}>
          {WORDS.addToAnswer}
        </Button>
      </div>
    </Sheet>
  );
}

/** What is drawn on; while the first picture is opened that is known already. */
function overOf(on: string | null, isTheirs: boolean, haveSome: boolean): string {
  if (on === null) return haveSome ? WORDS.onTheirs : WORDS.photo;
  return isTheirs ? WORDS.onTheirs : WORDS.onYours;
}

/** Opens the picture that is most likely meant, once, where none is open yet. */
function useFirst(drawing: Drawing, question: Question, picked: readonly number[]): void {
  const first = useRef({ question, picked });
  useEffect(() => {
    if (drawing.state().on !== null) return;
    const { question: asked, picked: chosen } = first.current;
    const pictures = asked.attached.filter((one) => one.kind === "picture");
    const mine = asked.choices.find((choice) => chosen.includes(choice.number))?.picture;
    const one = pictures.find((each) => each.file === mine) ?? pictures[0];
    if (one !== undefined) void drawing.on(one);
  }, [drawing]);
}

function TakePhoto({ isAnother, onTake }: { isAnother: boolean; onTake: (photo: Blob) => void }) {
  const field = useRef<HTMLInputElement>(null);
  return (
    <>
      <Button onClick={() => field.current?.click()}>{isAnother ? WORDS.anotherPhoto : WORDS.takePhoto}</Button>
      <input
        ref={field}
        hidden
        type="file"
        accept="image/jpeg,image/png"
        aria-label={WORDS.takePhoto}
        onChange={({ target }) => {
          const [photo] = target.files ?? [];
          // Emptied, so that the same one can be chosen again.
          target.value = "";
          if (photo !== undefined) onTake(photo);
        }}
      />
    </>
  );
}

interface PaperProps {
  readonly place: RefObject<HTMLCanvasElement | null>;
  readonly picture: Picture;
  readonly marks: Marks;
  readonly caption: string;
  readonly tool: Tool;
  readonly onDraw: (change: (marks: Marks) => Marks) => void;
}

/** The picture with what is drawn on it. The pen draws; with "Text" the last
 * words follow the finger, or the arrow keys. Nothing above or below it may
 * come or go with the first mark: the picture would move under the pen. */
function Paper({ place: paper, picture, marks, caption, tool, onDraw }: PaperProps) {
  const last = useRef<Place | null>(null);
  useEffect(() => {
    if (paper.current !== null) paint(picture, marks, paper.current);
  }, [picture, marks]);

  const placeOf = ({ clientX, clientY, currentTarget }: PointerEvent<HTMLCanvasElement>): Place => {
    const { left, top, width, height } = currentTarget.getBoundingClientRect();
    return [(clientX - left) / width, (clientY - top) / height];
  };
  const down = (event: PointerEvent<HTMLCanvasElement>) => {
    if (!event.isPrimary || event.button !== 0) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    const at = placeOf(event);
    last.current = at;
    if (tool === "pen") onDraw((now) => begun(now, at));
  };
  const move = (event: PointerEvent<HTMLCanvasElement>) => {
    const from = last.current;
    if (!event.isPrimary || from === null) return;
    const at = placeOf(event);
    last.current = at;
    onDraw((now) => (tool === "pen" ? extended(now, at) : moved(now, at[0] - from[0], at[1] - from[1])));
  };
  const up = () => void (last.current = null);
  const key = (event: KeyboardEvent) => {
    const by = ARROWS[event.key];
    if (by === undefined || tool !== "text") return;
    event.preventDefault();
    onDraw((now) => moved(now, by[0], by[1]));
  };

  const lines = marks.filter((mark) => mark.kind === "line").length;
  const words = marks.flatMap((mark) => (mark.kind === "words" ? [mark.text] : []));
  return (
    <canvas
      ref={paper}
      className={styles.paper}
      tabIndex={0}
      role="application"
      aria-label={WORDS.canvas(caption, lines, words)}
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={up}
      onPointerCancel={up}
      onKeyDown={key}
    />
  );
}
