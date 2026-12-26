# The oracle's app

The new page of the oracle, beside the one you know. It shows every project as a
line of tasks, puts your agents' questions in front of you, lets you change every
setting, and holds every project's documents. Open it with "New app" at the top of
today's page, or at the page's address with `/app/` behind it. Your phone is
already paired; there is nothing to install.

Everything the app cannot do yet opens today's page at the right place:
sign-offs, a conversation, a landing, the leftovers.

## Lines

Each project is a line. What is finished stands at the left, what is under way in
the middle, what comes next at the right. Scroll a line sideways; "Now" brings it
back.

**Your calls** stand above the lines: a question of an agent, a task that is cut
off, a suggestion. Each has one button, or says where on the Mac to act. With
none, the page begins "No calls for you."

Tap a task to see how it stands, what happens if you do nothing, and what you can
do: make it next, take it off the line, try it again, stop its waiting, say that
it is done already. Every button first says what it will do, and nothing happens
before your second tap. If the line changed in the meantime, nothing is done and
the page says so.

Tap a project's name for its line from top to bottom, with Pause, Resume and its
settings.

## A question of an agent

When an agent needs a decision of yours you get a notice that names the project,
and nothing of the question. Tap it, or the card. The page shows what it is about,
why it is asked now, each choice with what it leads to, and which one the agent
recommends.

- **Pick a choice, write your own words, or both.** Your words alone are a whole
  answer.
- **Ask back** when you cannot decide from it. The question stays open.
- **Photo or drawing.** Take a photo, or draw on the agent's picture. Where and
  with what a photo was taken is removed before it is kept.
- **Speak.** The page reads the question to you, writes down what you say, reads it
  back, and sends it only after your "yes" or a tap. No sound is kept. It needs one
  install on the Mac, below.
- **Later** reminds you in an hour, this evening or tomorrow. Nobody decides for
  you in the meantime.

The first answer counts, wherever you give it. For a minute you can change it.

## Settings

Every setting of a project and of this Mac, in plain words. A lock means: making
it safer is free, making it looser asks for your passkey. Pick a value and tap
"Save", or "Sign and save"; where the change is dangerous the page says what can go
wrong, directly above the button. A change can go into every project at once.

Each change is committed in its project on its own, and holds from the next task
on. To make the same change at the Mac, see
[Changing one setting](configuration.md#changing-one-setting).

Signing needs the page over HTTPS and a passkey: [Signed rulings](signed-rulings.md)
says how to make one.

## Library

The documents of every registered project, as they landed. "What's new" lists what
changed since you last looked. The search goes through all projects; words in
quotation marks are looked for as they stand. While a task changes a page, "Show the
draft" shows how it will be, with the changes marked.

**Leave a note** stands at every heading. Say what is wrong or missing; an agent makes an
item of the backlog of it and gives it its place on the line by how important it is,
high before medium before low. "Your notes" says what became of each. Private text is
refused, with the words marked. To tell an agent that is at work right now, send it the
note instead. "Tasks behind this page" leads to the tasks a page is the design of, and
"Read its design" on a task leads back.

A project's documents appear once they are built, which the Mac does by itself,
one project at a time, some minutes after a landing. A project says in one sentence
why it has none: often its documents' tools are not set up (`invariant docs venv` in
that project).

## Speaking your answer

```bash
invariant oracle speech install      # says what it fetches and how large it is, then asks
invariant oracle speech status
invariant oracle speech remove
```

What you say is written down on this Mac by whisper.cpp and goes nowhere else. The
default fits your Mac's chip; `--model turbo` is larger and hears better, `--model
small` is faster. The page also needs your device's microphone, which it asks for
when you tap.

## What is kept, and where

All of it on this Mac, in `~/.invariant/`, for you alone: the questions with your
answers (deleted 30 days after they are over, `oracle.questions.keep_days`), the
built documents, your notes on them (deleted 90 days after they are over), and when you
last looked at a page. The app itself keeps nothing
on your phone but where you were in a document and what you have typed and not
sent.
