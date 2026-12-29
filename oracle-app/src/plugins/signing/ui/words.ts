import { wordsOfNotSigned } from "../../../sdk";
import type { SigningKey } from "../entities/contract";
import type { WhyNot } from "../use-cases/deciding";
import type { NotLooked } from "../use-cases/newest";

/** The words of this feature's own controls. What is signed, and what follows, is worded by the Mac. */
export const WORDS = {
  signoff: "A sign-off",
  reading: "Opening it.",
  toLines: "Opening the lines.",
  lines: "To the lines",
  allLines: "All lines",
  settings: "Settings",
  thisMac: "This Mac",
  asks: "asks for your sign-off,",
  does: "What it does",
  more: "More about this choice",
  moreUnder: "When it is right, what is not checked, and how it is undone.",
  who: "Who asks, and why",
  signs: "What you sign",
  exact: "The exact lines you sign",
  sign: "Sign with your passkey",
  wait: "One moment",
  decline: "Decline",
  goBack: "Go back",
  done: "Done",
  atTheMac: "Sign it at the Mac",
  declineWorks: "Decline works here. To sign, run this line at the Mac:",
  noPasskeys: wordsOfNotSigned({ kind: "unavailable" }),
  copy: "Copy the line",
  ways: "Other ways through",
  instead: "Ask for this instead",
  example: "For example: only until the next release.",
  /** @param next what comes after it, in the Mac's words: a new request, or none */
  askedInstead: (way: string, next: string) => `Asked for “${way}” instead. ${next}`.trim(),
  over: "This request is over, so nothing can be asked for here.",
  insteadOf: "Asked for instead",
  unsent: "You had written this, and it was not sent:",
  means: "What each answer means",
  ifSigned: "If you sign, what is shown above is written and the agent carries on.",
  ifDeclined: "If you decline, nothing is written: the work stops and the agent reads your note.",
  ifNeither: (left: string | null) =>
    left === null
      ? "If you do neither, nothing is written, and the request ends by itself."
      : `If you do neither, nothing is written, and the request ends in ${left}.`,
  declining: {
    over: "Nothing is signed",
    title: "Decline this request?",
    says: "The work stops there, and the agent reads what you write. Leave the note empty to decline without one.",
    note: "Why, for the agent, if you like",
    most: (letters: number) => `At most ${letters} letters.`,
  },
  unsure: "The Mac did not answer. Looking whether your answer arrived there.",
  notArrived: "The Mac did not answer, and knows of no answer of yours. Nothing is written. Try again.",
  signers: {
    title: "Who can sign",
    wants: (name: string) => `A new device wants to sign as ${name}:`,
    made: "it was made",
    ifNotYours: "If it is not yours, say no. Until you answer it cannot sign anything.",
    approve: "Approve with my passkey",
    refuse: "It is not mine",
    atTheMac: "It is approved at the Mac, with this line:",
    approved: (device: string | null) => `${device ?? "The new device"} can sign now.`,
    refused: "It is gone, and it never signed anything.",
    notArrived: "The Mac did not answer, and it waits as before. Try again.",
    notLooked: "The Mac has not said yet whether this passkey still waits, so nothing was sent. Try again in a moment.",
    unnamed: "A passkey",
    here: "This device.",
    added: (day: string) => `Added on ${day}.`,
    last: "Last signed",
    remove: "Remove",
    onlyOne: "The last passkey cannot be removed here, because without one nothing could be signed.",
    kept: "A passkey is kept by the device and opened with your face, your finger or its code. Only the devices named here can sign for you.",
    make: "Make a passkey on this device",
  },
  making: {
    cannotYet: "This device cannot sign yet",
    canAlready: "This device can sign already",
    title: "Make a passkey",
    says: "With it you can sign from this device. Nothing is made until you tap the button, and it signs nothing until one of your other devices has approved it.",
    name: "Your name, as it stands on what you sign",
    unsure: "The Mac did not answer. Looking whether your passkey arrived there.",
    notArrived: "The Mac did not answer, and knows of no new passkey. The one just made signs nothing. Make another.",
    thisDevice: "This device",
    approveIt: "Now approve it",
    has: "This device has its passkey.",
    open: (name: string) => `Open Oracle on a device that already signs as ${name} and tap “Approve with my passkey”.`,
    noOther: "No other device at hand? The Mac can approve it too.",
    onlyTheMac: (name: string) => `No device signs as ${name} yet, so the Mac approves it, with this line:`,
    ifNobody: "If nobody approves it, it signs nothing.",
  },
  removing: {
    title: "Remove this passkey?",
    says: "It can sign nothing any more, from the moment you sign this. What it signed before stays signed.",
    thisOneCan: "Another device of yours has to sign the removal: this one can.",
    another: "Another device of yours has to sign the removal. Your browser asks for it.",
    sign: "Sign and remove",
    again: "Try again",
    unsure: wordsOfNotSigned({ kind: "unreached" }),
    notArrived: "The Mac did not answer. Nothing is removed.",
    elsewhere: "Remove it from a device that signs, or at the Mac.",
    done: "It is removed",
    after: "It can sign nothing any more. What it signed before stays signed.",
  },
} as const;

/** What a passkey goes by: the devices that hold it, as far as the Mac knows them. */
export const nameOf = ({ devices }: SigningKey): string => (devices.length === 0 ? WORDS.signers.unnamed : devices.join(", "));

type Own = Parameters<typeof wordsOfNotSigned>[1];

const wordsOf = (why: WhyNot, notArrived: string, own: Own): string =>
  why.kind === "not-arrived" ? notArrived : wordsOfNotSigned(why, own);

/** Why a yes or a no to a request came to nothing. */
export const wordsOfUnanswered = (why: WhyNot): string =>
  wordsOf(why, WORDS.notArrived, {
    "not-given": "No passkey was given, so nothing is signed. Try again, or decline.",
    failed: "The passkey could not be used, so nothing is signed. Try again, or decline.",
  });

/** Why one that waits is neither approved nor gone. */
export const wordsOfUnapproved = (why: WhyNot | NotLooked): string =>
  why.kind === "not-looked"
    ? WORDS.signers.notLooked
    : wordsOf(why, WORDS.signers.notArrived, {
        "not-given": "No passkey was given, so it still cannot sign. Try again.",
        failed: "The passkey could not be used, so it still cannot sign. Try again.",
      });

/** Why there is no new passkey. */
export const wordsOfUnmade = (why: WhyNot): string =>
  wordsOf(why, WORDS.making.notArrived, {
    "not-given": "No passkey was made. Try again, or go back.",
    failed: "This browser could not make a passkey. Try again, or go back.",
  });

