import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Recording } from "../use-cases/ports";
import { browserPictures, paint } from "./pictures";
import { addressOfPage, browserRecorder, isInstalled } from "./recorder";
import { createVoice } from "./voice";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  vi.useRealTimers();
});

describe("a picture drawn anew", () => {
  let calls: [string, ...unknown[]][] = [];
  let sizes: Record<string, number> = {};
  beforeEach(() => {
    [calls, sizes] = [[], { "image/png": 10, "image/jpeg": 5 }];
    const pen = new Proxy({} as Record<string, unknown>, {
      get: (held, name) =>
        name === "measureText" ? () => ({ width: 4000 }) : name in held ? held[name as string] : (...given: unknown[]) => void calls.push([String(name), ...given]),
    });
    vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(pen as never);
    vi.spyOn(HTMLCanvasElement.prototype, "toBlob").mockImplementation((done, type = "image/png") =>
      done(sizes[type] ? new Blob([new Uint8Array(sizes[type])], { type }) : null),
    );
  });
  const bitmap = (width: number, height: number) =>
    vi.stubGlobal("createImageBitmap", vi.fn(async () => ({ width, height, close: () => undefined })));

  it("is upright and at most 2048 on its long side", async () => {
    bitmap(4032, 3024);
    expect(await browserPictures.read(new Blob(["x"]))).toMatchObject({ width: 2048, height: 1536 });
    expect(createImageBitmap).toHaveBeenCalledWith(expect.anything(), { imageOrientation: "from-image" });
    bitmap(300, 1);
    expect(await browserPictures.read(new Blob(["x"]))).toMatchObject({ width: 300, height: 1 });
  });
  it("is nothing where the browser cannot read it", async () => {
    vi.stubGlobal("createImageBitmap", vi.fn(async () => Promise.reject(new Error("no picture"))));
    expect(await browserPictures.read(new Blob(["x"]))).toBeNull();
  });
  it("is a JPEG as a photo, and with a drawing whichever file is smaller", async () => {
    bitmap(300, 200);
    const picture = await browserPictures.read(new Blob(["bytes"]));
    if (picture === null) throw new Error("a picture");
    const line = [{ kind: "line" as const, points: [[0.5, 0.5] as const] }];
    expect((await browserPictures.bytes(picture, []))?.type).toBe("image/jpeg");
    expect((await browserPictures.bytes(picture, line))?.type).toBe("image/jpeg");
    sizes = { "image/png": 3, "image/jpeg": 5 };
    expect((await browserPictures.bytes(picture, line))?.type).toBe("image/png");
    sizes = { "image/jpeg": 5 };
    expect((await browserPictures.bytes(picture, line))?.type).toBe("image/jpeg");
  });
  it("has its marks where they were put, a tap as a dot and long words on the picture", async () => {
    bitmap(300, 200);
    const picture = await browserPictures.read(new Blob(["x"]));
    if (picture === null) throw new Error("a picture");
    calls = [];
    const canvas = document.createElement("canvas");
    paint(picture, [{ kind: "line", points: [[0.5, 0.5]] }, { kind: "line", points: [[0, 0], [1, 1]] }, { kind: "words", text: "long", at: [0, 0] }], canvas);
    expect([canvas.width, canvas.height]).toEqual([300, 200]);
    expect(calls.filter(([name]) => name === "lineTo").map(([, ...at]) => at)).toEqual([[150.1, 100], [300, 200]]);
    const [, , x, y] = calls.find(([name]) => name === "fillText") ?? [];
    expect(x).toBeCloseTo(141);
    expect(y as number).toBeGreaterThan(0);
  });
});

describe("the device's voice", () => {
  class Utterance extends EventTarget {
    voice: unknown = null;
    lang = "";
    constructor(readonly text: string) {
      super();
    }
  }
  const voices = (...list: [name: string, lang: string, localService: boolean, isDefault?: boolean][]) =>
    list.map(([name, lang, localService, isDefault = false]) => ({ name, lang, localService, default: isDefault }));
  function speaker(there: ReturnType<typeof voices>) {
    const said: Utterance[] = [];
    const speech = Object.assign(new EventTarget(), { getVoices: () => there, speak: (one: Utterance) => said.push(one), cancel: vi.fn() });
    vi.stubGlobal("speechSynthesis", speech);
    vi.stubGlobal("SpeechSynthesisUtterance", Utterance);
    return { said, speech, set: (now: typeof there) => void (there = now) };
  }

  it("is never one that is not on the device", async () => {
    const { said } = speaker(voices(["Google Deutsch", "de-DE", false], ["Samantha", "en-US", true]));
    const voice = createVoice();
    expect([await voice.has("de"), await voice.has("en")]).toEqual([false, true]);
    await voice.say(["Guten Tag."], "de");
    expect(said).toEqual([]);
  });
  it("is the user's own choice first, then a plain one, then any", () => {
    const chosen = (there: ReturnType<typeof voices>) => {
      const { said } = speaker(there);
      void createVoice().say(["Hello."], "en-GB");
      return (said[0]?.voice as { name: string }).name;
    };
    expect(chosen(voices(["Bells", "en-US", true], ["Samantha", "en-US", true], ["Mine", "en_US", true, true]))).toBe("Mine");
    expect(chosen(voices(["Bells", "en-US", true], ["Samantha", "en-US", true]))).toBe("Samantha");
    expect(chosen(voices(["Bells", "en-US", true]))).toBe("Bells");
  });
  it("is over with its last line, or when it is stopped, and what was stopped ends nothing later", async () => {
    const { said, speech } = speaker(voices(["Samantha", "en-US", true]));
    const voice = createVoice();
    const [ended, stopped] = [vi.fn(), vi.fn()];
    const first = voice.say(["One.", "Two."], "en").then(ended);
    said[0]?.dispatchEvent(new Event("end"));
    await Promise.resolve();
    expect(ended).not.toHaveBeenCalled();
    said[1]?.dispatchEvent(new Event("end"));
    await first;
    const second = voice.say(["Three."], "en").then(stopped);
    voice.stop();
    await second;
    expect(speech.cancel).toHaveBeenCalled();
    let isOver = false;
    void voice.say(["Four."], "en").then(() => (isOver = true));
    said[2]?.dispatchEvent(new Event("error"));
    await Promise.resolve();
    expect(isOver).toBe(false);
    voice.stop();
  });
  it("is waited for a moment, since a browser may name its voices late", async () => {
    const { speech, set } = speaker([]);
    const has = createVoice().has("en");
    set(voices(["Samantha", "en-US", true]));
    speech.dispatchEvent(new Event("voiceschanged"));
    expect(await has).toBe(true);
    vi.stubGlobal("speechSynthesis", undefined);
    expect(await createVoice().has("en")).toBe(false);
  });
});

describe("the microphone", () => {
  class Track extends EventTarget {
    stop = vi.fn();
  }
  class Recorder extends EventTarget {
    static last: Recorder;
    state = "inactive";
    mimeType = "audio/mp4";
    start() {
      this.state = "recording";
      Recorder.last = this;
    }
    stop() {
      this.state = "inactive";
      this.dispatchEvent(Object.assign(new Event("dataavailable"), { data: new Blob(["x"]) }));
      this.dispatchEvent(new Event("stop"));
    }
  }
  let track = new Track();
  let loud = 0;
  const context = { state: "running", close: vi.fn() };
  beforeEach(() => {
    [track, loud] = [new Track(), 0];
    vi.stubGlobal("MediaRecorder", Recorder);
    vi.stubGlobal("AudioContext", class {
      get state() {
        return context.state;
      }
      close = context.close;
      createAnalyser = () => ({ fftSize: 8, getFloatTimeDomainData: (into: Float32Array) => into.fill(loud) });
      createMediaStreamSource = () => ({ connect: () => undefined });
    });
    vi.stubGlobal("OfflineAudioContext", class {
      constructor(readonly channels: number, readonly length: number, readonly sampleRate: number) {
        expect([channels, sampleRate]).toEqual([1, 16_000]);
      }
      decodeAudioData = async () => ({ numberOfChannels: 2, getChannelData: (n: number) => new Float32Array([n, 1]) });
    });
    allow(async () => ({ getTracks: () => [track] }));
  });
  const allow = (getUserMedia: (() => Promise<unknown>) | null) =>
    Object.defineProperty(navigator, "mediaDevices", { value: getUserMedia && { getUserMedia }, configurable: true });
  const begin = async (how = { most: 120, word: false }) => (await browserRecorder.start(how)) as Recording;

  it("gives plain sound of one channel, and is let go at once", async () => {
    const recording = await begin();
    recording.stop();
    recording.stop();
    const sound = (await recording.sound) as Blob;
    expect([sound.type, sound.size]).toEqual(["audio/wav", 48]);
    const samples = new DataView(await sound.arrayBuffer());
    expect([samples.getInt16(44, true), samples.getInt16(46, true)]).toEqual([16384, 32767]);
    expect(track.stop).toHaveBeenCalledTimes(1);
  });
  it("ends by itself at its most", async () => {
    vi.useFakeTimers();
    const recording = await begin({ most: 2, word: false });
    vi.advanceTimersByTime(2000);
    vi.useRealTimers();
    expect(await recording.sound).toBeInstanceOf(Blob);
  });
  it("ends after a word where it listens for one", async () => {
    vi.useFakeTimers();
    const recording = await begin({ most: 10, word: true });
    vi.advanceTimersByTime(3000);
    loud = 0.3;
    vi.advanceTimersByTime(300);
    loud = 0;
    vi.advanceTimersByTime(900);
    expect(Recorder.last.state).toBe("recording");
    vi.advanceTimersByTime(300);
    expect(Recorder.last.state).toBe("inactive");
    expect(context.close).toHaveBeenCalled();
    vi.useRealTimers();
    await recording.sound;
  });
  it("is interrupted when something else takes it, or the page is left", async () => {
    const taken = await begin();
    track.dispatchEvent(new Event("ended"));
    expect(await taken.sound).toBe("interrupted");
    const left = await begin();
    vi.spyOn(document, "visibilityState", "get").mockReturnValue("hidden");
    document.dispatchEvent(new Event("visibilitychange"));
    expect(await left.sound).toBe("interrupted");
  });
  it("says that its own sound cannot be read", async () => {
    vi.stubGlobal("OfflineAudioContext", class {
      decodeAudioData = async () => Promise.reject(new Error("no"));
    });
    const recording = await begin();
    recording.stop();
    expect(await recording.sound).toBe("unreadable");
  });
  it.each([["NotAllowedError", "refused"], ["NotFoundError", "missing"], ["AbortError", "unable"]])("%s is %s", async (name, fault) => {
    allow(async () => Promise.reject(new DOMException("no", name)));
    expect(await browserRecorder.start({ most: 1, word: false })).toBe(fault);
  });
  it("is none where the page has no right to one, or no recorder", async () => {
    allow(null);
    expect(await browserRecorder.start({ most: 1, word: false })).toBe("unable");
    allow(async () => ({ getTracks: () => [track] }));
    vi.stubGlobal("MediaRecorder", class {
      constructor() {
        throw new Error("no form of sound");
      }
    });
    expect(await browserRecorder.start({ most: 1, word: false })).toBe("unable");
    expect(track.stop).toHaveBeenCalled();
  });
  it("knows a page that was opened from the home screen, and its address", () => {
    vi.stubGlobal("matchMedia", () => ({ matches: false }));
    expect(isInstalled()).toBe(false);
    vi.stubGlobal("matchMedia", () => ({ matches: true }));
    expect([isInstalled(), addressOfPage()]).toEqual([true, location.href]);
  });
});
