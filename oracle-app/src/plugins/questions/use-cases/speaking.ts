import { type Heard, getQuestionsIdSpeechHeard, postQuestionsIdSpeech } from "../entities/contract";
import {
  type Answer,
  type Cancel,
  type Clock,
  type Reader,
  type Sender,
  createWatched,
} from "../../../sdk/use-cases";
import type { Spoken } from "./answering";
import type { Recorded, Recorder, RecorderFault, Recording, Voice } from "./ports";

/** The most of an answer, in seconds, as the engine has it (`oracle/speech`). */
const LONGEST = 120;
/** Of a yes. It ends by itself after the word. */
const LONGEST_YES = 10;
const MOST_BYTES = 4_000_000;

/** Milliseconds between two looks at what the Mac makes of a recording. */
const LOOK = 1000;
const LOOK_AFTER_SILENCE = 2000;
/** So often in a row nobody answers before it is given up. */
const PATIENCE = 30;

export type SpeakingFault =
  | { readonly kind: RecorderFault | "interrupted" | "unreadable" | "unreached" }
  /** Nothing was heard, or the Mac did not take it: its own words. */
  | { readonly kind: "nothing" | "refused-by-mac"; readonly says: string };

export interface SpeakingState {
  /** `writing`: it is being written down on the Mac. */
  readonly step: "ready" | "reading" | "opening" | "listening" | "writing" | "understood";
  /** Whether the device has a voice of its own for the question; null until it is known. */
  readonly voice: "there" | "none" | null;
  readonly heard: Heard | null;
  /** How the yes to it stands: `asked` waits for a tap, `unclear` heard no yes. */
  readonly yes: "asked" | "reading" | "listening" | "writing" | "unclear";
  readonly fault: SpeakingFault | null;
}

/**
 * An answer by speaking (ADR-045 I11): read aloud, recorded, written down on
 * the Mac, read back, and sent only after a yes. Each step a tap begins ends
 * what was under way before it, the microphone too.
 */
export interface Speaking {
  state(): SpeakingState;
  watch(changed: () => void): Cancel;
  /** Looks for a voice. A phone lets it speak only inside a tap, so this comes before one. */
  ready(): Promise<void>;
  listen(lines: readonly string[]): Promise<void>;
  quiet(): void;
  speak(): Promise<void>;
  /** The user is done, with the answer or with the yes. */
  finish(): void;
  /** Listens for the yes once more. */
  sayYes(): Promise<void>;
  /** The yes itself. It says whether the answer was kept. */
  yes(): Promise<boolean>;
  leave(): void;
}

export interface SpeakingParts {
  readonly id: string;
  readonly language: string;
  readonly reader: Reader;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly voice: Voice;
  readonly recorder: Recorder;
  readonly send: (heard: Spoken) => Promise<boolean>;
}

/** What it would write down, without the words that say so. */
export function bodyOf(says: string): string {
  const at = says.indexOf(": ");
  return at < 0 ? says : says.slice(at + 2);
}

const FIRST: SpeakingState = { step: "ready", voice: null, heard: null, yes: "asked", fault: null };

export function createSpeaking(parts: SpeakingParts): Speaking {
  const { id, language, reader, sender, clock, voice, recorder } = parts;
  const state = createWatched<SpeakingState>(FIRST);
  const set = (more: Partial<SpeakingState>) => state.set({ ...state.get(), ...more });

  /** Counts what was begun, so nothing that ends late goes on. */
  let turn = 0;
  let recording: Recording | null = null;
  let next: Cancel | null = null;

  function begin(): number {
    turn += 1;
    voice.stop();
    recording?.stop();
    recording = null;
    next?.();
    next = null;
    return turn;
  }

  /** A recording from its first sound to its last, or why there is none; null once it is too late. */
  async function record(mine: number, how: { most: number; word: boolean }, begun: () => void) {
    const opened = await recorder.start(how);
    if (mine !== turn) {
      if (typeof opened !== "string") opened.stop();
      return null;
    }
    if (typeof opened === "string") return opened;
    recording = opened;
    begun();
    const sound: Recorded = await opened.sound;
    if (mine !== turn) return null;
    recording = null;
    return sound;
  }

  /** What the Mac made of it, asked for until it is there; null once it is too late. */
  async function written(mine: number, sound: Blob, of: "answer" | "yes"): Promise<Answer<Heard> | null> {
    let answer = await sender.send(postQuestionsIdSpeech, sound, { parts: { id }, query: { of }, most: MOST_BYTES });
    let heard = answer.ok ? answer.data : null;
    let silences = 0;
    while (mine === turn && heard?.state === "working") {
      await new Promise<void>((go) => (next = clock.after(silences > 0 ? LOOK_AFTER_SILENCE : LOOK, go)));
      if (mine !== turn) return null;
      answer = await reader.read(getQuestionsIdSpeechHeard, { parts: { id, heard: heard.id } });
      if (answer.ok) [heard, silences] = [answer.data, 0];
      else if (answer.problem.kind !== "unreached" || (silences += 1) > PATIENCE) return answer;
    }
    return mine === turn ? answer : null;
  }

  function faultOf(answer: Answer<Heard>): SpeakingFault | null {
    if (answer.ok) {
      return answer.data.state === "done" ? null : { kind: "nothing", says: answer.data.why ?? "" };
    }
    const { problem } = answer;
    return problem.kind === "refused" ? { kind: "refused-by-mac", says: problem.says } : { kind: "unreached" };
  }

  async function speak(): Promise<void> {
    const mine = begin();
    set({ step: "opening", heard: null, fault: null, yes: "asked" });
    const sound = await record(mine, { most: LONGEST, word: false }, () => set({ step: "listening" }));
    if (sound === null) return;
    if (typeof sound === "string") return set({ step: "ready", fault: { kind: sound } });
    set({ step: "writing" });
    const answer = await written(mine, sound, "answer");
    if (answer === null) return;
    const fault = faultOf(answer);
    if (fault !== null || !answer.ok) return set({ step: "ready", fault });
    set({ step: "understood", heard: answer.data });
    if (state.get().voice !== "there") return;
    set({ yes: "reading" });
    await voice.say([bodyOf(answer.data.says ?? "")], language);
    if (mine === turn) await hearYes();
  }

  async function hearYes(): Promise<void> {
    const mine = begin();
    set({ yes: "asked", fault: null });
    const sound = await record(mine, { most: LONGEST_YES, word: true }, () => set({ yes: "listening" }));
    if (sound === null) return;
    // The tap is always there, so a yes that was not heard is said and no more.
    if (typeof sound === "string") return set({ yes: "unclear", fault: { kind: sound } });
    set({ yes: "writing" });
    const answer = await written(mine, sound, "yes");
    if (answer === null) return;
    if (answer.ok && answer.data.yes) return void (await yes());
    set({ yes: "unclear", fault: answer.ok ? null : faultOf(answer) });
  }

  async function yes(): Promise<boolean> {
    const { heard } = state.get();
    if (heard === null) return false;
    begin();
    set({ yes: "asked", fault: null });
    return parts.send({ id: heard.id, choices: heard.choices, words: heard.words });
  }

  function rest(): void {
    begin();
    set({ step: "ready", heard: null, yes: "asked", fault: null });
  }

  return {
    state: state.get,
    watch: state.watch,
    async ready() {
      const has = await voice.has(language);
      set({ voice: has ? "there" : "none" });
    },
    async listen(lines) {
      if (state.get().voice !== "there") return;
      const mine = begin();
      set({ step: "reading", heard: null, fault: null });
      await voice.say(lines, language);
      if (mine === turn) set({ step: "ready" });
    },
    quiet: rest,
    speak,
    finish: () => recording?.stop(),
    async sayYes() {
      if (state.get().heard !== null) await hearYes();
    },
    yes,
    leave: rest,
  };
}
