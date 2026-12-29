import type { Question } from "../entities/contract";
import type { Fault } from "../use-cases/answering";
import type { PictureFault } from "../use-cases/picture";
import type { SpeakingFault } from "../use-cases/speaking";

/** The words of this feature's own controls. What a question says is its agent's,
 * and what became of an answer is the engine's to say. */
export const WORDS = {
  title: "A question",
  reading: "Reading the question.",
  asks: "asks,",
  /** "1 of 3" comes from the engine. */
  place: (place: string) => `Question ${place}`,
  next: "Look at the next one",
  lines: "Back to the lines",
  toLines: "Opening the lines.",

  lacksTitle: "Not complete",
  lacks: "The agent left something out. You can ask it back.",
  about: "What this is about",
  whyNow: "Why now",
  choice: "Your choice",
  choices: "Your choices",
  severalMay: "You may take more than one.",
  recommends: "The agent recommends this:",
  noChoice: "Take no choice",
  helps: "What helps",
  example: "For example:",
  suggests: "What the agent would write",
  takeIt: "Use these words",
  attached: "Attached",
  open: (caption: string) => `Open: ${caption}`,
  own: "Your own words, if you like",
  ownHint: "Add to a choice, or answer freely.",
  ownOpen: "Your answer",
  ownOpenHint: "In your own words.",
  added: "Goes with your answer",
  photo: "Your photo",
  drawing: "Your drawing",
  takeAway: "Take it away",
  yourAnswer: "Your answer to the question",
  send: "Send my answer",
  sending: "Sending your answer.",
  first: "Pick a choice, write something or add a picture first.",
  askBack: "Ask back",
  photoOrDrawing: "Photo or drawing",
  speak: "Speak",
  later: "Later",
  unsure: "The Mac did not answer. Looking whether your answer arrived.",
  leaveIt: "Leave my answer as it was",

  whole: "See it whole",
  wholeOf: (caption: string) => `See it whole: ${caption}`,
  larger: "At its real size",
  smaller: "Fit it in",
  beside: "Beside it",
  nothingBeside: "Nothing",
  noPicture: "This picture cannot be shown now.",
  noText: "This text cannot be read now.",
  readingText: "Reading it.",
  library: "Open it in the Library",
  asItWas: "This is how the page was when the agent asked.",

  you: "You",
  youSpoken: "You, spoken",
  agent: "Agent",
  oracle: "Oracle",

  talk: "You asked back",
  replied: "The agent replied.",
  staysOpen: "The question stays open",
  whatToKnow: "What do you want to know?",
  somethingElse: "Ask something else",
  cannotDecide: "I cannot decide from this",
  ask: "Ask",
  asking: "Asking the agent.",
  noReply: "The agent has your question. Its reply comes here by itself.",
  backToChoice: "Back to my choice",

  keepsWaiting: "The agent keeps waiting",
  remindMe: "Remind me",
  nobodyDecides: "Nobody decides for you in the meantime.",
  noReminder: "Put it back on top now",
  puttingOff: "Telling the Mac.",

  sentTo: "Sent to the agent",
  written: "Your answer is written down",
  done: "Done",
  change: "Change it, within one minute",
  nextQuestion: "The next question",
  notSent: "Your words were not sent.",
  notSentOther: "What you had picked was not sent.",
  notSentHint: "They stay here until you clear them.",
  clear: "Clear them",
  takenBack: "The agent took the question back",

  drawTitle: "Draw what you mean",
  onTheirs: "On the agent’s picture",
  onYours: "On your photo",
  onNothing: "Take a photo and draw on it, or send it as it is.",
  which: "Picture",
  opening: "Opening the picture.",
  canvas: (caption: string, lines: number, words: readonly string[]) =>
    [
      `${caption}.`,
      `Your drawing on it: ${lines === 1 ? "1 line" : `${lines} lines`}.`,
      words.length > 0 && `Your words on it: ${words.join(", ")}.`,
    ]
      .filter(Boolean)
      .join(" "),
  pen: "Pen",
  text: "Text",
  undo: "Undo",
  takePhoto: "Take a photo",
  anotherPhoto: "Take another photo",
  penHint: "Draw with your finger or the mouse. Who cannot draw writes: your own words are a whole answer.",
  textHint: "Your words come into the middle. Move them with your finger, the mouse or the arrow keys.",
  wordsOnIt: "Words on the picture",
  putThere: "Put them there",
  addToAnswer: "Add to my answer",
  adding: "Sending the picture to the Mac.",

  readsYouSpeak: "Oracle reads, you speak",
  speakTitle: "Answer by speaking",
  understoodTitle: "What I understood",
  soundHint: "Nothing is heard and nothing is said before you tap.",
  listen: "Listen",
  stopReading: "Stop reading",
  isReading: "Reading the question to you.",
  noVoice: "This device has no voice of its own for this question, so it is not read to you.",
  sayIt: "Say my answer",
  micOpening: "Asking for the microphone. Your device may ask you first.",
  listening: "Listening. Say your answer, then tap.",
  iAmDone: "I am done",
  writing: "Writing down what you said, on your Mac. It can take half a minute.",
  wouldWrite: "I would write down:",
  yesHint: "Say “yes”, say it again, or tap. The agent goes on only after your yes.",
  yesTapHint: "Tap yes, or say it again. The agent goes on only after your yes.",
  readingBack: "Reading it back to you.",
  listeningYes: "Listening for your yes.",
  writingYes: "Finding out whether that was a yes.",
  unclear: "I heard no clear yes, so nothing was sent.",
  yes: "Yes, that is my answer",
  yesByVoice: "Say yes",
  again: "Say it again",
  correct: "Correct it by typing",
  type: "Type my answer",
  dictate: "The microphone key of your keyboard works in every field here, too.",
  typedStays: "What you typed is not sent with it. It stays in its field.",
} as const;

const NOT_THERE: Record<Fault["what"], string> = {
  answer: "The Mac did not answer, and your answer is not there. Everything is still here: send it again.",
  ask: "The Mac did not answer, and your question is not there. It is still here: ask again.",
  later: "The Mac did not answer, so nothing was changed. Try again.",
};

/** Why something was not sent, and that nothing is lost. */
export function wordsOfFault({ what, why }: Fault): string {
  switch (why.kind) {
    case "refused":
      return why.says;
    case "too-long":
      return "This is too long to send. Make it shorter. Nothing was sent.";
    case "unpaired":
      return "This device is not trusted any more, so nothing was sent. Trust it again from the Mac.";
    case "moved":
    case "other-version":
      return "The Mac has a newer page than this one, so nothing was sent. Load the page again: what you wrote stays.";
    case "not-looked":
      return "The Mac has not said yet how this question stands now, so nothing was sent. Try again in a moment.";
    case "unreached":
    case "not-arrived":
      return NOT_THERE[what];
  }
}

export function wordsOfPicture(fault: PictureFault): string {
  switch (fault.kind) {
    case "refused":
      return fault.says;
    case "not-read":
      return "This picture cannot be read here. Take another, or choose a JPEG or PNG.";
    case "gone":
      return "The agent’s picture cannot be opened now. Try again.";
    case "not-made":
      return "This browser could not make a picture of it. Say it in your own words.";
    case "too-long":
      return "This picture is too large to send.";
    default:
      return "The Mac did not answer, so the picture was not sent. It is still here: try again.";
  }
}

export function wordsOfSpeaking(fault: SpeakingFault): string {
  switch (fault.kind) {
    case "refused":
      return "The microphone is not allowed for this page. Allow it in the settings of your device, then try again.";
    case "missing":
      return "This device has no microphone that can be used now.";
    case "unable":
      return "This page cannot use the microphone here.";
    case "interrupted":
      return "The recording was interrupted, so none of it was kept. Say it again.";
    case "unreadable":
      return "This browser could not read its own recording. Say it again, or type your answer.";
    case "unreached":
      return "The Mac did not answer. Nothing was sent. Say it again.";
    default:
      return fault.says;
  }
}

export const inSafari = (address: string) => `Speaking works in Safari on this device: ${address}`;

/** What is said between the agent's own sentences, in the languages it is known in. */
const BETWEEN: Record<string, { recommends: string; suggests: string; signs: string }> = {
  en: {
    recommends: "The agent recommends:",
    suggests: "The agent would write:",
    signs: "It will ask for your sign-off afterwards.",
  },
  de: {
    recommends: "Der Agent empfiehlt:",
    suggests: "Der Agent würde schreiben:",
    signs: "Danach wird deine Unterschrift gebraucht.",
  },
};

const ended = (text: string) => (/[.!?…]$/.test(text.trim()) ? text.trim() : `${text.trim()}.`);

/** What is read aloud: the question, each choice by number and title, and what is recommended. */
export function aloud({ question, choices, open, speaking }: Question): readonly string[] {
  const between = BETWEEN[speaking.language.split("-")[0] ?? ""];
  const best = choices.find((choice) => choice.why !== null);
  return [
    question,
    ...choices.map(({ number, title, signs }) =>
      [`${number}: ${ended(title)}`, signs !== null && between?.signs].filter(Boolean).join(" "),
    ),
    best && between && `${between.recommends} ${ended(best.title)} ${ended(best.why ?? "")}`,
    open && between && `${between.suggests} ${ended(open.answer)} ${ended(open.why)}`,
  ].filter((line): line is string => typeof line === "string");
}
