"use client";

import { type RefObject, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { createKept, useBusy, useHost, useRunning, useSender } from "../../../sdk";
import { browserPictures } from "../adapters/pictures";
import { browserRecorder } from "../adapters/recorder";
import { createVoice } from "../adapters/voice";
import { isTouched } from "../entities/draft";
import { type Answering, type AnsweringState, createAnswering } from "../use-cases/answering";
import { type Drawing, type DrawingState, createDrawing } from "../use-cases/picture";
import { type Speaking, type SpeakingState, createSpeaking } from "../use-cases/speaking";

/** The feature put together for one question: every port gets its adapter here. */
export interface Desk {
  readonly answering: Answering;
  readonly drawing: Drawing;
}

export function useDesk(id: string): Desk & { readonly state: AnsweringState } {
  const { reader, files, clock } = useHost();
  const sender = useSender();
  const [desk] = useState<Desk>(() => ({
    answering: createAnswering({ id, reader, sender, clock, kept: createKept(`oracle.question.${id}`) }),
    drawing: createDrawing({ id, sender, files, pictures: browserPictures }),
  }));
  const { answering, drawing } = desk;
  useRunning(answering);
  const state = useSyncExternalStore(answering.watch, answering.state, answering.state);
  useDrawing(drawing);
  useBusy(isTouched(state.draft) || state.sending !== null || drawing.isTouched());
  return { ...desk, state };
}

export const useDrawing = (drawing: Drawing): DrawingState =>
  useSyncExternalStore(drawing.watch, drawing.state, drawing.state);

/** Speaking, for as long as its sheet is there: the microphone goes with it. */
export function useSpeaking(id: string, language: string, answering: Answering) {
  const { reader, clock } = useHost();
  const sender = useSender();
  const [speaking] = useState<Speaking>(() =>
    createSpeaking({
      id,
      language,
      reader,
      sender,
      clock,
      voice: createVoice(),
      recorder: browserRecorder,
      send: answering.sendSpoken,
    }),
  );
  useEffect(() => {
    void speaking.ready();
    return speaking.leave;
  }, [speaking]);
  const state: SpeakingState = useSyncExternalStore(speaking.watch, speaking.state, speaking.state);
  useBusy(state.step !== "ready");
  return { speaking, state };
}

/** Gives the keyboard to what it is put on, each time `when` becomes true. */
export function useFocus<T extends HTMLElement>(when: boolean): RefObject<T | null> {
  const place = useRef<T>(null);
  useEffect(() => {
    if (when) place.current?.focus();
  }, [when]);
  return place;
}
