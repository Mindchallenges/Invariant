import type { Voice } from "../use-cases/ports";

/** A browser may name its voices only some time after it was asked. */
const PATIENCE = 1500;

/** Plain voices of Apple's. Among the others of a Mac are some that sing or whisper. */
const PLAIN = ["Samantha", "Daniel", "Alex", "Karen", "Anna", "Petra", "Markus"];

const speech = (): SpeechSynthesis | null => globalThis.speechSynthesis ?? null;
const baseOf = (language: string) => language.toLowerCase().split(/[-_]/)[0];

/** Only a voice on the device: another would send the question to its maker. */
function voiceFor(language: string): SpeechSynthesisVoice | null {
  const own = (speech()?.getVoices() ?? []).filter(
    (voice) => voice.localService && baseOf(voice.lang) === baseOf(language),
  );
  const isPlain = ({ name }: SpeechSynthesisVoice) => PLAIN.some((plain) => name.startsWith(plain));
  return own.find((voice) => voice.default) ?? own.find(isPlain) ?? own[0] ?? null;
}

function voicesKnown(speaker: SpeechSynthesis): Promise<void> {
  if (speaker.getVoices().length > 0) return Promise.resolve();
  return new Promise((known) => {
    speaker.addEventListener("voiceschanged", () => known(), { once: true });
    setTimeout(known, PATIENCE);
  });
}

export function createVoice(): Voice {
  let over: (() => void) | null = null;
  // Held for as long as they are said: some browsers forget the end of one nobody holds.
  let saying: SpeechSynthesisUtterance[] = [];

  function stop(): void {
    const done = over;
    [over, saying] = [null, []];
    if (done === null) return;
    speech()?.cancel();
    done();
  }

  return {
    async has(language) {
      const speaker = speech();
      if (speaker === null) return false;
      await voicesKnown(speaker);
      return voiceFor(language) !== null;
    },
    // Nothing is waited for before the first word: a phone speaks only inside the tap.
    say(lines, language) {
      stop();
      const [speaker, voice] = [speech(), voiceFor(language)];
      if (speaker === null || voice === null || lines.length === 0) return Promise.resolve();
      return new Promise((done) => {
        over = done;
        saying = lines.map((line) => {
          const one = new SpeechSynthesisUtterance(line);
          [one.voice, one.lang] = [voice, voice.lang];
          return one;
        });
        const mine = saying;
        const ended = () => {
          if (saying === mine) stop();
        };
        for (const one of mine) {
          one.addEventListener("error", ended);
          speaker.speak(one);
        }
        mine.at(-1)?.addEventListener("end", ended);
      });
    },
    stop,
  };
}
