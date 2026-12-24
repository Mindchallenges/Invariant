/** The one form the Mac takes (ADR-045 I11): one channel, 16 bits, this many a second. */
export const RATE = 16_000;

const HEAD = 44;
const SAMPLE = 2;

/** Samples between -1 and 1 as a WAV file. */
export function wavOf(samples: Float32Array): ArrayBuffer {
  const size = samples.length * SAMPLE;
  const file = new DataView(new ArrayBuffer(HEAD + size));
  const word = (at: number, text: string) =>
    [...text].forEach((letter, n) => file.setUint8(at + n, letter.charCodeAt(0)));
  word(0, "RIFF");
  file.setUint32(4, HEAD - 8 + size, true);
  word(8, "WAVEfmt ");
  file.setUint32(16, 16, true);
  file.setUint16(20, 1, true);
  file.setUint16(22, 1, true);
  file.setUint32(24, RATE, true);
  file.setUint32(28, RATE * SAMPLE, true);
  file.setUint16(32, SAMPLE, true);
  file.setUint16(34, 8 * SAMPLE, true);
  word(36, "data");
  file.setUint32(40, size, true);
  samples.forEach((sample, n) => {
    const held = Math.max(-1, Math.min(1, sample));
    file.setInt16(HEAD + n * SAMPLE, Math.round(held * (held < 0 ? 0x8000 : 0x7fff)), true);
  });
  return file.buffer;
}

/** The root of the mean square of the samples. */
export function loudnessOf(samples: Float32Array): number {
  if (samples.length === 0) return 0;
  return Math.sqrt(samples.reduce((sum, sample) => sum + sample * sample, 0) / samples.length);
}

/** As loud as the engine takes for a voice (`oracle/speech`, 200 of 32768). */
const VOICE = 200 / 32_768;
/** Quiet for so many milliseconds after a voice, and the word is over. */
const PAUSE = 1000;

/** Tells when somebody who said a word is done with it. */
export function createPause(): { isOver(loudness: number, now: number): boolean } {
  let heardAt: number | null = null;
  return {
    isOver(loudness, now) {
      if (loudness >= VOICE) heardAt = now;
      return heardAt !== null && now - heardAt > PAUSE;
    },
  };
}
