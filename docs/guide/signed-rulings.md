# Signed rulings

Some changes need your ruling: an exception to a guideline you own, a rule
loosened or retired, a plug-in marked essential or its capabilities
approved. The commands that record one (`invariant guidelines except`,
`loosen`, `retire`, `plugins essential`, `plugins approve`, `adopt`, and
`invariant override` on a guideline you own) ask you at a terminal. A session
with no terminal, such as one the chain started, used to stop there until
you came to the Mac.

With a passkey registered, you can give the ruling from the oracle page
instead. The command files a signing request, the page shows it (and pushes
it, where you turned notifications on), you tap Sign… and confirm with your
face, finger or passcode, and the command checks the signature and writes
the ruling in the same call. No agent can make that signature: the key never
leaves your device. The decisions behind it are in
[ADR-037](../decisions/ADR-037-signed-rulings.rst).

You need the oracle page over HTTPS ([The oracle on your
phone](oracle-web.md), steps 1 to 4): a passkey needs a secure page.

## 1. Register a passkey on the oracle page

Open the oracle page. The Sessions screen has a **Signatures** section with
a row "This device's passkey".

1. Type your name in the field "Your name, as rulings are given (--by)".
   Use the name you give rulings under; it is the `--by` of every ruling
   this key signs.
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

A lost or retired device's key is revoked at a terminal:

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

There is no Decline button. To refuse a ruling, leave the request unsigned
and stop the session's wait yourself: interrupt it in its window and say
what to do instead. An agent never takes an unsigned request as a no.

## What the agents do while they wait

`feature-architect` and `compliance-reviewer` run a ruling command
themselves only when the change cannot land without it: a finding on a rule
you own that blocks and that they cannot fix in the code. Every other
proposal stays a line in their report for you to run, as before.

For a blocking ruling, with a signer registered, the agent:

1. tells the oracle it is waiting: the session reports `needs-user`, naming
   the command, so the page shows it as needing you; the chain waits on it,
   and nothing is paused;
2. runs the command with `--json` and `--by` set to your signer's name, so
   it never answers a question at a terminal;
3. waits for the command's own wait to end, and runs the same command again
   each time it ends unsigned, so it finds the same request and does not
   push it twice, until you sign;
4. once signed, reports `working` again and carries the ruleset and
   `signed-rulings.jsonl` as part of the change.

It never goes on without your signature and never writes the ruling, the
ruleset or the signers by hand. A refused signature, or any other refusal,
is handed back to you with the command's output; it is not retried.

With no signer registered nothing changes: the agent proposes the line and
hands the ruling back to you. With several signer names it does the same, since
which of you rules is not the agent's to choose.

## Guideline verdicts are the agent's own

You are not asked to sign the agents' judgement verdicts. `compliance-reviewer`
judges each guideline the change owes a verdict, records the verdicts itself
with `invariant guidelines verdicts submit`, and goes on with the landing. The
verdicts are evidence in the pipeline's record, and the gate checks them like
any other.

A "Verdicts to sign" card appears on the page only where the agent could not
record them itself: its host refused its `verdicts submit` for permission.
Then it files them with `invariant guidelines verdicts propose`, reports that
it waits, and you keep or reject each verdict and sign the ones you keep, as
for a ruling. A forced advance is never the agent's: where a run cannot land
without one, it hands you the exact line to run.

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
| "refused: … names no registered signer" | The ruling's `--by` must be a signer's name exactly as `invariant guidelines signer list` prints it. |
| "Not signed: …" on the card | The page refused the signature, naming why: an expired request, a revoked key, or a cancelled passkey sheet. Sign again, or rerun the command for a fresh request. |
| `invariant doctor` warns on its signing requests row | A request or a registration is waiting for you: sign or approve it on the page, or run the terminal line it names. |
