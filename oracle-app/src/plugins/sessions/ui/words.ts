import { type Problem, type WhyNotDone, wordsOfNotSigned, wordsOfProblem } from "../../../sdk";
import type { Conversation } from "../entities/contract";
import type { WhyNot } from "../use-cases/exchange";
import type { WhyLost } from "../use-cases/telling";

/** The words of this feature's own controls. What is said of a task, and of what was sent, is the Mac's. */
export const WORDS = {
  task: "A task",
  reading: "Opening it.",
  toLines: "Opening the lines.",
  lines: "To the lines",
  allLines: "All lines",
  look: "Look at it",
  going: "What is going on",
  next: "Suggested next step",
  last: "Last message",
  nothingSaid: "Nothing was said yet.",
  by: { you: "You", agent: "Agent" },
  open: "Open the conversation",
  far: "How far it is",
  more: "More you can do",
  recent: "Recent",
  stops: "What stops it",
  notFound: "What it found cannot be read now.",
  ways: "Ways through",
  waysPast: (rule: string) => `Ways through: ${rule}`,
  noWays: "The ways through cannot be read now. Write to the agent, or look at it on the Mac.",
  moreStops: (count: number) => `${count} more. They show here once one of these is settled.`,
  none: "None of these? Write to the agent in your own words.",
  reply: "Reply",
  tell: "Tell the agent to do this",
  /** "Sending", as the Mac says it, "in 4 seconds". */
  inSeconds: (says: string, seconds: number) => `${says} in ${seconds} ${seconds === 1 ? "second" : "seconds"}`,
  sayIt: "Answer it in its own conversation on the Mac, with this sentence:",
  copySentence: "Copy the sentence",
  runIt: "Run this line at the Mac:",
  copyLine: "Copy the line",
  cannotTell: "This page cannot write to the task’s conversation. Answer it on the Mac.",
  told: (way: string) => `You told the agent: “${way}”.`,
  unsure: "The Mac did not answer. Looking whether your choice arrived there.",
  notArrived: "The Mac did not answer, and knows of no choice of yours. Nothing was sent. Try again.",
  forgotten: "The Mac started again and does not know what became of it. Look at the conversation.",
  changed: "This has changed. Look again.",
  unsent: "You had written this, and it was not sent:",
  putAway: "Put it away",

  conversation: "A conversation",
  itsTalk: ", conversation",
  whose: (project: string, title: string) => `${project}, ${title}`,
  talk: "What was said",
  theTask: "The task",
  readingAgain: "Reading it again.",
  readingFurther: "Reading what was said before.",
  notAnswered: "The Mac did not answer.",
  tryAgain: "Try again",
  cut: "It goes on. The rest is on the Mac.",
  newOnes: "New messages",
  yours: { message: "A message of yours", interrupt: "Stop", question: "Your answer", permission: "Your answer" },
  again: "Send it again",
  /** Where it could be sent again and its words are gone. */
  writeAgain: "Its words are not kept here any more. Write it again.",
  lost: "The Mac started again and does not know what became of it.",
  message: "Message the agent",
  send: "Send",
  stop: "Stop what the agent does now",
  left: (count: number) => (count === 1 ? "1 letter left" : `${count} letters left`),
  commandsFound: (count: number) => (count === 1 ? "1 command" : `${count} commands`),
  menus: "Commands that open a menu work only on the Mac.",
  unsureSent: "The Mac did not answer. Looking whether it arrived there.",
  notArrivedSent: "The Mac did not answer, and knows of nothing new from you. Nothing was sent. Try again.",
  cannotWrite: "Nothing can be sent there now. Look at it on the Mac.",
  itAsks: "This is what it asks for:",
  theLine: "What it asks for",
  itAdds: "It adds this rule:",
  asking: "Asking the Mac what this would do.",
  over: "It can no longer be confirmed.",
  lookAgain: "Look again",
  goBack: "Go back",
  own: "In your own words",
  ownLabel: "Your answer",
  sendAnswer: "Send the answer",
  openHead: "Open the top of the page",
  openField: "Open the field",
  openAsked: "Open what is asked",
  notCurrent: "Not up to date",

  leftovers: {
    title: "Leftovers",
    reading: "Reading…",
    closed: (count: number) => `Tasks whose conversation is closed, ${count}`,
    landed: (count: number) => `Tasks that have landed, ${count}`,
    conversations: (count: number) => `Conversations without a task, ${count}`,
    folders: (count: number) => `Left-over folders, ${count}`,
  },

  opening: {
    over: "New conversation",
    title: "Open a new conversation?",
    reading: "Reading it.",
    name: "Name",
    message: "First message, if you like",
    hint: "Leave it empty to start without one",
    model: "Model",
    looked: "What was looked at just now",
    technical: "Exact command and folder",
    /** What the Mac calls the exact command among them. */
    command: "Command",
    open: "Open the conversation",
    wait: "One moment",
    goBack: "Go back",
    done: "Done",
    /** The Mac's own sentence, for a message that is too long to be sent to it. */
    tooLong: (most: number) =>
      `This message is too long: ${most} letters is the most. Shorten it, or write the rest once the conversation is open.`,
    atTheMac: "Run this line at the Mac:",

    whichModel: "Which model?",
    lock: "Asks for your passkey.",
    locked: "This one asks for your passkey when you open the conversation.",
    take: "Take it",

    signature: "Your signature",
    signs: (name: string) => `It is for this conversation alone: “${name}”. Without it, the conversation does not open.`,
    begins: "It begins with your message:",
    noPasskeys: wordsOfNotSigned({ kind: "unavailable" }),
    unsure: "The Mac did not answer. Looking whether the conversation opened there.",
    notArrived: "The Mac did not answer and knows of no new conversation. Look under “Leftovers” before you open another one.",

    ends: { there: "It is open", "looked-for": "It is opening", unseen: "It is not to be seen" },
  },
} as const;

/** Why a choice came to nothing. */
export function wordsOfUntold(why: WhyNot): string {
  if (why.kind === "not-arrived") return WORDS.notArrived;
  if (why.kind === "changed") return WORDS.changed;
  return why.kind === "closed" ? (why.says ?? WORDS.cannotTell) : wordsOfProblem(why);
}

/** Why a message or an answer was not sent. */
export function wordsOfUnsent(why: WhyNot): string {
  if (why.kind === "not-arrived") return WORDS.notArrivedSent;
  if (why.kind === "changed") return WORDS.changed;
  return why.kind === "closed" ? (why.says ?? WORDS.cannotWrite) : wordsOfTap(why);
}

/** Why a conversation was not opened. */
export function wordsOfNotOpened(why: WhyNotDone): string {
  if (why.kind === "not-done") return why.says;
  return why.kind === "not-arrived" ? WORDS.opening.notArrived : wordsOfProblem(why);
}

/** Why what was said before does not come. */
export const wordsOfFurther = (why: Problem): string => wordsOfTap(why);

/** Nothing tries again by itself after a tap, so nothing says that it does. */
const wordsOfTap = (why: Problem): string => (why.kind === "unreached" ? WORDS.notAnswered : wordsOfProblem(why));

/** The row the foot folds to: what is asked, else why nothing can be written, else what is typed; and what a tap opens. */
export function footRow({ asks, may }: Pick<Conversation, "asks" | "may">, draft: string, gone: string | null): { readonly row: string; readonly opens: string } {
  if (gone === null && asks !== null) return { row: asks.short, opens: WORDS.openAsked };
  return { row: gone ?? may.why_not ?? (draft.trim() || WORDS.message), opens: WORDS.openField };
}

/** Why no more is known of one that was sent. */
export const wordsOfLost = (why: WhyLost): string => (why.kind === "forgotten" ? WORDS.forgotten : wordsOfProblem(why));
