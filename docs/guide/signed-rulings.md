# Signed rulings

Some changes need your ruling: an exception to a guideline you own, a rule
loosened, retired or added, a plug-in marked essential or its capabilities
approved. The commands that record one (`invariant guidelines except`,
`loosen`, `retire`, `add`, `plugins essential`, `plugins approve`, `adopt`, and
`invariant override` on a guideline you own) ask you at a terminal. A session
with no terminal, such as one the chain started, used to stop there until
you came to the Mac.

With a passkey registered, you can give the ruling from the oracle page
instead. The command files a signing request, the page shows it (and pushes
it, where you turned notifications on), you tap Sign… and confirm with your
face, finger or passcode, and the command checks the signature and writes
the ruling in the same call. No agent can make that signature: the key never
leaves your device. A queue entry on a costly model is signed the same way,
and only that way ([Queue entries on a costly
model](#queue-entries-on-a-costly-model)). The decisions behind it are in
[ADR-037](../decisions/ADR-037-signed-rulings.rst).

You need the oracle page over HTTPS ([The oracle on your
phone](oracle-web.md), steps 1 to 4): a passkey needs a secure page.

## 1. Register a passkey on the oracle page

Open the oracle page. The Sessions screen has a **Signatures** section with
a row "This device's passkey".

1. Type your name in the field "Your name, as rulings are given (--by)".
   Use the name you give rulings under at a terminal; it is the name every
   ruling this key signs records, and the name an agent asks with `--to`.
2. Tap **Register…** and confirm the passkey with your face, finger or
   passcode. If it says "Getting the passkey ready", tap Register… again a
   moment later.

The page files a pending registration and shows the line that adds it,
`invariant guidelines signer add <pending-id>`, the id twelve hex digits.
Nothing signs yet.

## 2. Add the signer at a terminal

The first key under a name is added once, by you, at a terminal on the Mac:

```bash
invariant guidelines signer add <pending-id>
```

It shows the name, the key and the host name the key is bound to, and asks
`Add this signer? [y/N]`. It writes the signer under `signing.signers` in
your user config (`~/.invariant/config.yaml`). It refuses with no terminal or
under `--json`, so no agent can run it for you.

If your user config holds comments, the command does not rewrite it: it
prints the block to add by hand instead.

```bash
invariant guidelines signer list    # signers, revoked keys, pending registrations
```

The page's passkey row then reads "Signs as <name> (added <date>)".

## 3. Add a further device

Each device has its own passkey. Register it on that device's page as in
step 1, under the **same name**. Then either:

- tap **Approve…** on the pending registration, on a device that already
  signs under that name, and confirm with its passkey. The Mac checks the
  signature and adds the new key itself; nothing is run at a terminal. Or
- run `invariant guidelines signer add <pending-id>` at a terminal, as for
  the first key.

Approve… is offered only for a name that already has a key, for 24 hours
after the registration was filed. A registration under a new name is added
at a terminal. If your user config holds comments, Approve… says so and
names the terminal line instead.

## 4. Revoke a key

A lost or retired device's key is removed in the oracle's app, under "Who can sign": another of
your passkeys signs it, never the one that goes, and the last one stays. Or it is revoked at a
terminal:

```bash
invariant guidelines signer list              # find its key id
invariant guidelines signer revoke <key-id>
```

It shows the signer, the key, its host and the date it was added, says when
it is the name's last key or the last key of all, and asks `Revoke this key?
[y/N]`. A revoked key is removed from the signers and remembered under
`signing.revoked`: it signs nothing again, and it cannot be added or approved
again. Rulings already landed stay as they are. Once the last key is revoked,
rulings with no terminal are refused again until you add a signer.

## 5. Sign a ruling

When a command needs your ruling and you have a signer, it files a request
and waits. The page shows the request as a card under Signatures: the
project, the command, exactly what it will write, the question and who signs
it. Read it, tap **Sign…** and confirm. The card says "Signed. The command
writes it now." and the waiting command writes the ruling.

What you sign is the exact change: the files, their content before and
after, the reason. A request is good for 24 hours. A signature is checked
when the page receives it and again by the command before it writes; a
changed file, another reason or a revoked key is refused, and nothing is
written.

Every signed ruling is also written to `signed-rulings.jsonl` beside the
ruleset, and its ruled entry names it (`signed: <record id>`). Both are
committed with the change, and the landing checks the signature again.

## Decline a ruling

To refuse a ruling, tap **Decline…** on its card instead of Sign…. You may
write a note for the agent, up to 280 characters, saying why or what to do
instead; then tap **Decline**. No passkey is needed: a decline writes
nothing, it only ends the wait. Each decline goes to the oracle's audit log
with your note and the device it came from.

The card says "Declined. The command stops and the agent reads your note."
and goes. The waiting command stops at once, exits 1 and writes nothing; its
output says `declined on the oracle page: <your note>` (under `--json`,
`refused: "declined"` with `declined: {note, route}`). Every ruling's card has
Decline…: a guideline ruling, a queue entry on a costly model and a
session's continuation.

A declined request stays declined for its 24 hours: running the same command
again answers "declined" at once, with no new card and no push. A changed
command (another path, reason or rule) is a new request.

A decline can also name the way you want instead, one of those that the
request itself carries: fix the cause, a pass for one file, and so on. The
command then ends with that way and the line to run, for example `The user asks
for “Give this file a standing pass” instead. Run: invariant guidelines except
...` (`route` under `--json`). Nothing is let through by asking: a way you have
to sign comes back to you as a new request.

Until increment 8 of the signed-rulings design (ADR-037 ruling 25) there
was no Decline button; interrupting the session in its window still works,
and an agent never takes an unsigned request as a no.

## What the agents do while they wait

`feature-architect` and `compliance-reviewer` run a ruling command
themselves only when the change cannot land without it: a finding on a rule
you own that blocks and that they cannot fix in the code. Every other
proposal stays a line in their report for you to run, as before.

For a blocking ruling, with a signer registered, the agent:

1. tells the oracle it is waiting: the session reports `needs-user`, naming
   the command, so the page shows it as needing you; the chain waits on it,
   and nothing is paused;
2. runs the command with `--json` and `--to` set to your signer's name, so
   it asks you rather than acting as you, and never answers a question at a
   terminal. On this route the command refuses `--by`: that is your own
   name, given at a terminal. `loosen` takes its severity as
   `--level warn|off`, so its `--to` names the signer too;
3. waits for the command's own wait to end, and runs the same command again
   each time it ends unsigned, so it finds the same request and does not
   push it twice, until you sign;
4. once signed, reports `working` again and carries the ruleset and
   `signed-rulings.jsonl` as part of the change.

It never goes on without your signature and never writes the ruling, the
ruleset or the signers by hand. A refused signature, or any other refusal,
is handed back to you with the command's output; it is not retried.

When you decline, the agent reads your note and acts on it: it fixes the
code so the ruling is no longer needed, or changes what it asks (another
path, reason or rule), which files a new request, and never runs the same
command again. Where you asked for another way, it takes that one and no
other. With no note, or a note it cannot act on, it reports that it
needs you, quoting your note, and hands the ruling back.

With no signer registered nothing changes: the agent proposes the line and
hands the ruling back to you. With several signer names it does the same, since
which of you rules is not the agent's to choose.

## Guideline verdicts are the agent's own

You are not asked to sign the agents' judgement verdicts. `compliance-reviewer`
judges each guideline the change owes a verdict, records the verdicts itself
with `invariant guidelines verdicts submit`, and goes on with the landing. The
verdicts are evidence in the pipeline's record, and the gate checks them like
any other.

Your instruction file says so, where it carries the `guidelines/index` block
(which `invariant init` inserts, and `invariant guidelines render` keeps
current; a store project's local wiring has none yet). The block opens with a
short paragraph, "How agents are overseen here", stating your ruling and the
checks the engine makes on every verdict; the agent's brief opens with the
same paragraph, and `verdicts submit` repeats its verdicts line after what it
recorded. `guidelines.injection.oversight: false` turns the paragraph off.

Where the host denies the agent its `verdicts submit`, the agent stops and
hands you the exact submit line to run. There is no command left to file
verdicts for your signature: `invariant guidelines verdicts propose` and its
"Verdicts to sign" card were retired. You see every recorded verdict
afterwards on the oracle page's Reviews screen, and may overturn any. A forced advance is never the agent's either: where a run cannot
land without one, it hands you the exact line to run.

## Queue entries on a costly model

A queue entry may name the model its window runs on (`invariant queue add
REF --model <model>`, or `invariant queue model Q<n> <model>` for a queued
one). An entry on a model at or above your minimum model, Fable by default,
is added or switched only once you sign it: the command files a signing
request, the page shows it with the entry and the model, and the command
waits as a ruling's does. Once signed, the entry is an ordinary entry and the
chain runs it on that model, its design agent too, with no further signature.
Each such entry is signed on its own; an entry on a model below the line, or
on none, needs nothing.

The line is two keys of the `signing` block in your user config, which only
you edit:

```yaml
signing:
  minimum_model: fable                       # absent: the host's default
  model_ladder: [haiku, sonnet, opus, fable] # lowest first; absent: the host's
```

A model is placed on the ladder by its name, ignoring case, so
`claude-fable-5` stands on `fable`. A model on no rung needs your signature.
Raising or lowering `minimum_model` moves the line at once.

A session continued by `invariant session next` asks again: its continuation
on the same model is a new entry, so it files its own request and waits, and
if you do not sign in the wait the window stays open, naming the request.

Declining such a request writes nothing on that model. For `queue add` and
`queue model` the session may add the entry, or keep it, with no model, so it
runs on the default model, and it says so in its report. A declined
continuation is queued on the default model at once, its reason saying the
model was declined, you are told, and the next window starts. At
each launch the entry's signature is checked again; an entry whose signature
does not hold (written into the queue by hand, or copied from another entry)
runs on the default model, and you are told.

## On a timeout

The command waits `signing.wait_minutes` minutes (10 by default, at most
120), set in the `signing` block of your user config. On its own, when the
wait ends unsigned, it says `not signed: request <id> still waits on the
oracle page` and writes nothing. The request stays open:

- sign it on the page, then run the same command again: it finds the request
  and uses your signature;
- run it with the same arguments, and do not edit the ruleset in between: a
  changed plan is a new request.

An agent does this rerun by itself. A request left unsigned for 24 hours
expires; the next run files a new one and pushes it again.

To change the wait, edit `signing.wait_minutes` in your user config yourself:
an agent's edit of the `signing` block is refused.

## Troubleshooting

| Symptom | What to do |
|---|---|
| The Signatures section says "Signing needs the page over HTTPS." | Turn on HTTPS certificates ([The oracle on your phone](oracle-web.md), step 2) and open the page at the Mac's Tailscale name. |
| "This browser cannot use passkeys." | Use the device's own browser, or the page added to the home screen. |
| "No passkey was made: …" | The reason follows. Type your name first, then tap Register… once the page says it is ready. |
| The command says "refused: a ruling on a guideline is the user's to record … at a terminal" | No signer is registered. Register a passkey and add the signer (steps 1 and 2), or run the command at a terminal. |
| "refused: … names no registered signer" | The command's `--to` must be a signer's name exactly as `invariant guidelines signer list` prints it. |
| "refused: --by is the ruler's own name at a terminal" | Without a terminal, or under `--json`, the command asks a signer instead: give `--to <signer>`, or nothing when one signer is registered. At a terminal, `--by` is your own name. |
| "Not signed: …" on the card | The page refused the signature, naming why: an expired request, a revoked key, or a cancelled passkey sheet. Sign again, or rerun the command for a fresh request. |
| The command says "declined on the oracle page" at once | The request was declined within the last 24 hours. Change the command (another path, reason or rule) for a new request, or wait for it to expire. |
| `invariant doctor` warns on its signing requests row | A request or a registration is waiting for you: sign or approve it on the page, or run the terminal line it names. |
