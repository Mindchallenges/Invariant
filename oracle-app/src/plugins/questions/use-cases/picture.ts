import { type Attached, getQuestionsIdFilesFile, postQuestionsIdFiles } from "../entities/contract";
import type { Added } from "../entities/draft";
import { type Marks, NONE, isDrawn } from "../entities/marks";
import { type Cancel, type Files, type Problem, type Sender, createWatched } from "../../../sdk/use-cases";
import type { Picture, Pictures } from "./ports";

/** The most bytes of one picture, as the engine has it (`core/pictures`). */
const MOST = 10_000_000;

/** What is drawn on where it is none of the agent's pictures. */
const PHOTO = "photo";

export type PictureFault = Problem | { readonly kind: "not-read" | "gone" | "not-made" };

export interface DrawingState {
  /** The agent's file it is on, or "photo"; null before there is one. */
  readonly on: string | null;
  readonly picture: Picture | null;
  readonly marks: Marks;
  readonly step: "opening" | "ready" | "sending";
  readonly fault: PictureFault | null;
}

/**
 * One picture to draw on, and what is drawn on each so far (ADR-045 I10). It
 * outlives its sheet, so closing that loses nothing.
 */
export interface Drawing {
  state(): DrawingState;
  watch(changed: () => void): Cancel;
  /** One of the agent's pictures. */
  on(attached: Pick<Attached, "file">): Promise<void>;
  /** A photo, or any picture of the user's. */
  take(photo: Blob): Promise<void>;
  draw(change: (marks: Marks) => Marks): void;
  /** Whether there is anything of the user's on it: a photo is, all of it. */
  canSend(): boolean;
  /** Whether something is drawn or taken anywhere that was not sent. */
  isTouched(): boolean;
  /** Hands it to the Mac; what it is there, or null where it was not kept. */
  send(): Promise<Added | null>;
}

export interface DrawingParts {
  readonly id: string;
  readonly sender: Sender;
  readonly pictures: Pictures;
  readonly files: Files;
}

const BLANK: DrawingState = { on: null, picture: null, marks: NONE, step: "ready", fault: null };

export function createDrawing({ id, sender, files, pictures }: DrawingParts): Drawing {
  const state = createWatched<DrawingState>(BLANK);
  const set = (more: Partial<DrawingState>) => state.set({ ...state.get(), ...more });
  /** By what they are drawn on. */
  const drawn = new Map<string, Marks>();
  /** Counts what was asked for, so that a slow picture takes no other's place. */
  let turn = 0;

  async function show(on: string, opened: Promise<Picture | null>, fault: "gone" | "not-read") {
    turn += 1;
    const mine = turn;
    set({ step: "opening", fault: null });
    const picture = await opened;
    if (mine !== turn) return;
    if (picture === null) return set({ step: "ready", fault: { kind: fault } });
    // A new photo has nothing on it yet; a picture that is looked at again has.
    if (on === PHOTO) drawn.delete(PHOTO);
    set({ on, picture, marks: drawn.get(on) ?? NONE, step: "ready" });
  }

  async function opened(file: string): Promise<Picture | null> {
    const answer = await files.read(getQuestionsIdFilesFile, { parts: { id, file } });
    return answer.ok ? pictures.read(answer.data) : null;
  }

  const canSend = () => {
    const { on, marks, step } = state.get();
    return step === "ready" && on !== null && (on === PHOTO || isDrawn(marks));
  };

  return {
    state: state.get,
    watch: state.watch,
    on: ({ file }) => show(file, opened(file), "gone"),
    take: (photo) => show(PHOTO, pictures.read(photo), "not-read"),
    draw(change) {
      const { on, marks, step } = state.get();
      if (on === null || step !== "ready") return;
      const now = change(marks);
      drawn.set(on, now);
      set({ marks: now, fault: null });
    },
    canSend,
    isTouched: () => state.get().on === PHOTO || [...drawn.values()].some(isDrawn),
    async send() {
      const { on, picture, marks } = state.get();
      if (!canSend() || on === null || picture === null) return null;
      set({ step: "sending", fault: null });
      const file = await pictures.bytes(picture, marks);
      if (file === null) return set({ step: "ready", fault: { kind: "not-made" } }), null;
      const query: Record<string, string> = on === PHOTO ? {} : { over: on };
      const answer = await sender.send(postQuestionsIdFiles, file, { parts: { id }, query, most: MOST });
      if (!answer.ok) return set({ step: "ready", fault: answer.problem }), null;
      drawn.delete(on);
      state.set(on === PHOTO ? BLANK : { ...state.get(), marks: NONE, step: "ready" });
      return { file: answer.data.file, kind: isDrawn(marks) ? "drawing" : "photo" };
    },
  };
}
