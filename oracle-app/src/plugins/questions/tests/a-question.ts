import type { Answered, Heard, Question } from "../entities/contract";

/** A whole question for the tests; what a test is about it says itself. */
export function aQuestion(more: Partial<Question> = {}): Question {
  return {
    id: "q1",
    project: "/work/billing",
    name: "Billing",
    tint: 1,
    asked: 400,
    question: "How should the finished tasks be drawn?",
    asks: "Nothing else starts in Billing until you answer.",
    about: "The page draws each project as a line of tasks.",
    why_now: "The line is built next. The history goes on without it.",
    choices: [
      {
        number: 1,
        title: "Smaller",
        leads_to: "More of them fit on a small screen.",
        picture: "small",
        why: "You look for what comes, not for what is done.",
        signs: null,
      },
      {
        number: 2,
        title: "As large as the others",
        leads_to: "Easier to tap, and only two fit.",
        picture: null,
        why: null,
        signs: "It will ask for your sign-off afterwards.",
      },
    ],
    open: null,
    many: false,
    attached: [
      { file: "small", kind: "picture", caption: "Finished tasks drawn smaller", width: 300, height: 200, page: null, section: null },
      { file: "large", kind: "picture", caption: "All of one size", width: 300, height: 200, page: null, section: null },
      { file: "notes", kind: "text", caption: "What was tried", width: null, height: null, page: null, section: null },
      { file: "kept", kind: "page", caption: "The colours", width: null, height: null, page: "architecture/panel", section: "Tokens" },
    ],
    talk: [],
    place: null,
    following: null,
    lacks: [],
    state: "open",
    later: [
      { when: "hour", words: "In one hour, at 11:00" },
      { when: "tomorrow", words: "Tomorrow, at 8:00" },
    ],
    put_off: null,
    answer: null,
    taken_back: null,
    speaking: { can: true, why_not: null, language: "en" },
    technical: [{ name: "Question", value: "q1" }],
    turn: "t1",
    ...more,
  };
}

export function anAnswer(more: Partial<Answered> = {}): Answered {
  return {
    at: 900,
    choices: [1],
    files: [],
    got: "Kept. The agent reads it when it is back.",
    until: 960,
    where: "Answered in Oracle",
    words: "",
    ...more,
  };
}

export function aHearing(more: Partial<Heard> = {}): Heard {
  return {
    id: "h1",
    state: "done",
    text: "The first one, but in grey.",
    choices: [1],
    words: "but in grey.",
    says: "I would write down: Smaller. But in grey.",
    yes: false,
    why: null,
    ...more,
  };
}
