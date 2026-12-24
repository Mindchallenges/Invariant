import { RATE, createPause, loudnessOf, wavOf } from "../entities/sound";
import type { Recorded, Recorder, RecorderFault } from "../use-cases/ports";

/** Milliseconds between two looks at how loud it is. */
const LOOK = 100;

/**
 * Whatever this browser recorded as plain sound. The browser's own decoder
 * brings it to the rate of the context it is asked in.
 */
async function plainSound(recorded: Blob): Promise<Recorded> {
  try {
    const context = new OfflineAudioContext(1, 1, RATE);
    const sound = await context.decodeAudioData(await recorded.arrayBuffer());
    const [first = new Float32Array(), ...others] = Array.from({ length: sound.numberOfChannels }, (_none, n) =>
      sound.getChannelData(n),
    );
    const mixed = first.map((sample, at) => others.reduce((sum, one) => sum + (one[at] ?? 0), sample) / (others.length + 1));
    return new Blob([wavOf(mixed)], { type: "audio/wav" });
  } catch {
    return "unreadable";
  }
}

/** Calls back when a word was said and is over. Where the browser lets nobody
 * listen in, it never does, and the recording ends at its most. */
function afterAWord(stream: MediaStream, isOver: () => void): () => void {
  if (typeof AudioContext === "undefined") return () => undefined;
  const context = new AudioContext();
  const ear = context.createAnalyser();
  context.createMediaStreamSource(stream).connect(ear);
  const [samples, pause] = [new Float32Array(ear.fftSize), createPause()];
  const looks = setInterval(() => {
    ear.getFloatTimeDomainData(samples);
    if (context.state === "running" && pause.isOver(loudnessOf(samples), performance.now())) isOver();
  }, LOOK);
  return () => {
    clearInterval(looks);
    void context.close();
  };
}

function faultOf(error: unknown): RecorderFault {
  const { name } = (error ?? {}) as Partial<Error>;
  if (name === "NotAllowedError" || name === "SecurityError") return "refused";
  return name === "NotFoundError" || name === "OverconstrainedError" ? "missing" : "unable";
}

/**
 * The microphone through the browser's own recorder (ADR-045 I11). No script of
 * ours stands in the sound's way, so the page's policy needs no exception: an
 * audio worklet would be a file of its own, and its older cousin loses sound
 * whenever the page is busy.
 */
export const browserRecorder: Recorder = {
  async start({ most, word }) {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") return "unable";
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    } catch (error) {
      return faultOf(error);
    }
    const letGo = () => stream.getTracks().forEach((track) => track.stop());
    let recorder: MediaRecorder;
    try {
      recorder = new MediaRecorder(stream);
    } catch {
      letGo();
      return "unable";
    }

    const parts: Blob[] = [];
    let wasStopped = false;
    const stop = () => {
      if (recorder.state === "inactive") return;
      wasStopped = true;
      recorder.stop();
    };
    // Another app or a call has it now, or the page is not looked at any more.
    const takenAway = () => recorder.state !== "inactive" && recorder.stop();
    const hidden = () => document.visibilityState === "hidden" && takenAway();

    const sound = new Promise<Recorded>((done) => {
      recorder.addEventListener("dataavailable", ({ data }) => void parts.push(data));
      recorder.addEventListener("stop", () => {
        clearTimeout(end);
        quiet();
        document.removeEventListener("visibilitychange", hidden);
        letGo();
        done(wasStopped ? plainSound(new Blob(parts, { type: recorder.mimeType })) : "interrupted");
      });
    });
    recorder.addEventListener("error", takenAway);
    stream.getTracks().forEach((track) => track.addEventListener("ended", takenAway));
    document.addEventListener("visibilitychange", hidden);
    const quiet = word ? afterAWord(stream, stop) : () => undefined;
    const end = setTimeout(stop, most * 1000);
    recorder.start();
    return { sound, stop };
  },
};

/** Whether the page was opened from the home screen, where some devices have no microphone. */
export function isInstalled(): boolean {
  const { standalone } = navigator as { standalone?: boolean };
  return standalone === true || matchMedia("(display-mode: standalone)").matches;
}

export const addressOfPage = (): string => location.href;
