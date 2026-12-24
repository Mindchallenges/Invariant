import type { Marks } from "../entities/marks";

/** A picture in this page's hands, upright and no larger than it is sent. */
export interface Picture {
  readonly width: number;
  readonly height: number;
}

/** Pictures drawn anew (an Adapter's port, docs/guidelines/patterns, gof.adapter). */
export interface Pictures {
  /** A file as this browser draws it; null where this browser cannot read it. */
  read(file: Blob): Promise<Picture | null>;
  /** A new file with the marks on it, and nothing of the old one's own data. */
  bytes(picture: Picture, marks: Marks): Promise<Blob | null>;
}

/**
 * The device's own voice (an Adapter's port, docs/guidelines/patterns, gof.adapter).
 * No other is ever used: it could send the text away.
 */
export interface Voice {
  /** Whether there is one on the device that speaks this language. */
  has(language: string): Promise<boolean>;
  /** Says the lines, one after the other. It is over when they are, or when it was stopped. */
  say(lines: readonly string[], language: string): Promise<void>;
  stop(): void;
}

/** Why the microphone gives nothing. */
export type RecorderFault = "refused" | "missing" | "unable";

/** What became of a recording. */
export type Recorded = Blob | "interrupted" | "unreadable";

export interface Recording {
  /** Plain sound, once it was stopped, by whoever stopped it. */
  readonly sound: Promise<Recorded>;
  stop(): void;
}

/** The microphone, as plain sound (an Adapter's port, docs/guidelines/patterns, gof.adapter). */
export interface Recorder {
  /** Asks for the microphone. `most` is in seconds; `word` ends it by itself after one. */
  start(how: { readonly most: number; readonly word: boolean }): Promise<Recording | RecorderFault>;
}
