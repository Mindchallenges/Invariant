A new task, and a new conversation
==================================

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`. Of the two drawings of a new task the user picked B: words
first, the rest one sentence whose words can be tapped. How it works is :need:`DEC_ADR_045_I26C`, and what comes of the words
:doc:`/architecture/functions/oracle-app/a-task-is-added`. How the new conversation works is :need:`DEC_ADR_045_I26D`, and the way it takes
:ref:`from the app <start-from-the-app>`.

.. ui:: The app's sheets for a new task and a new conversation
   :id: UI_APP_NEW_TASK
   :uses: COMP_APP_QUEUES, COMP_ORACLE_ADDING, COMP_APP_SESSIONS, COMP_ORACLE_NEWTALK
   :decided_by: DEC_ADR_045_I26, DEC_ADR_045_I26C, DEC_ADR_045_I26D, DEC_ADR_009_D16

   Work put on a project's line in the user's own words, and a conversation opened by hand.

.. mermaid::

   stateDiagram-v2
       Project --> Task: Add a task
       Task --> Choices: a tap on an underlined word
       Choices --> Task: Take it, or Go back
       Task --> Passkey: Put it on the line, with a bigger model or effort, or a route with fewer checkpoints
       Task --> OnTheLine: Put it on the line
       Passkey --> OnTheLine: Use my passkey
       Passkey --> Task: Go back, or nobody signed
       OnTheLine --> Task: it was not written, and why
       OnTheLine --> Project: Done, Show it on the line, Take it off again
       Project --> Conversation: New conversation
       Conversation --> Models: a tap on Model
       Models --> Conversation: Take it, or Go back
       Conversation --> Signature: Open the conversation, with a bigger model
       Conversation --> Opening: Open the conversation
       Signature --> Opening: Use my passkey
       Signature --> Conversation: Go back, or nobody signed
       Opening --> Conversation: it did not open, and why
       Opening --> Talk: Open the conversation, once it is there
       Opening --> Project: Done

Board 26, B · A new task
------------------------

"Add a task" is the first button on a project's screen (:doc:`line`). It is there where the project can be read. It opens a sheet; on a Mac that is the panel at the right,
over the project's screen. Every sentence below comes from the Mac but the names of the fields, the buttons, the joints of the one sentence and what the app says
where the Mac does not answer.

1. "New task", and as the title "Add a task". The first line, by its state:

   .. list-table::
      :header-rows: 1
      :widths: 34 66

      * - State
        - What it says
      * - A task can be put on this line
        - "Say what should be done. The rest is filled in as Billing usually has it, and you can change it. Nothing goes on the line until you put it there."
      * - The project's line, or its settings, cannot be read now
        - "The line of Billing cannot be read now, so nothing can be put on it. Pick another project, or look at it on the Mac."; where no other can be read
          "The line of Billing cannot be read now, so nothing can be put on it. Look at it on the Mac." What a task there works with: "What a task in Billing
          works with cannot be read now, so nothing can be put on its line.", and the same end. The field stays; the one sentence has the project alone, and there is no main button
      * - No project is on this Mac's list
        - "No project is registered on this Mac, so there is no line to put a task on."
      * - The project the sheet was opened for is gone
        - "This project is not here any more."

2. **What should be done?** One field of several lines, which the agent gets as it is, after what every task is told to begin with. It takes 2000 letters, and says how many are left near the end.
3. One sentence on ``bg``, whose underlined words can be tapped: "In **Billing**, **at the end** of the line, as **a
   new feature**, with **Opus** at **high effort**.", and under it "Tap a word to change it." The other places read "**next** on the line" and "**after “Send the invoice again”** on the line". A route that is not called "A …" is said as "a task of the route “No steps at all”".
4. "Put it on the line" (main), and under it what comes of the task (:ref:`below <oracle-app-new-task-then>`).

**A tapped word** opens its choices in the sheet's place, each a list with "Take it" (main) and "Go back". What was picked before is marked. Whichever is tapped, the sheet is as it was with all that was typed, and the keyboard is on the word again.

- *the place:* "Where on the line?", with how many are before the end: "12 tasks are ahead of it now.", "1 task is ahead of it now.", or "No task is ahead of it." The choices: "Next, after the task under way" ("Next, after the tasks under way", or "Next" where none is); "At the end"; and "After one I choose", "Then it
  also waits until that one has landed.", which opens the tasks it may stand behind, "After which task?", each by its title: those under way and those to come, but none that is cut off, waits in a circle or is only a suggestion. Where there is none, that choice is not drawn. The main button is "Take this place";
- *the route:* "Which route?", "Billing’s tasks take the route “A new feature”.", and where one has fewer checkpoints "One with fewer checkpoints needs your passkey.";
- *the model:* "Which model?", "Billing’s tasks run on Opus.", and where a bigger one can be picked "A bigger one spends more of the week’s budget, so it needs your passkey." Under a name what it means: "Smaller and faster.", "Bigger. It spends more of the week’s budget.";
- *the effort:* "Which effort?", "Billing’s tasks run at high effort.", and where a higher one can be picked "A higher one spends more of the week’s budget, so it needs your passkey.";
- *the project:* "Which project?", "Your words stay. The rest is filled in anew.", every project by its name. One that cannot be read says "Its line cannot be read now." or "What its tasks work with cannot be read now." and cannot be picked. Another project has other routes and models, so what was picked of them goes back to "as the project has it", the place to the end, and the words stay.

Each of the three lists begins with "As the project has it: Opus". A choice that asks for the passkey has the lock. The sentence above the list says why; picking one says "This one asks for your passkey when you put the task on the line.", and where it is dangerous the warning of
:doc:`be-careful` stands above "Take it": "Nothing checks the work before it lands."

.. _oracle-app-new-task-then:

**What comes of it,** under the button, from the moment the sheet is open:

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - State of the line
     - What it says
   * - Tasks here start by themselves
     - "It starts by itself when its turn comes. Until then you can move it or take it off."
   * - The line is paused
     - "Nothing starts here until you resume it. Until it starts you can move it or take it off."
   * - Something else holds it until the user acts, or the week's budget does
     - what the line's own sheet says of it (``linehalts``), for example "This week’s budget cannot be read, so nothing starts by itself until it can, or until you let it go ahead.", then "Until it starts you can move it or take it off."
   * - The project starts nothing by itself
     - "Nothing on this line starts by itself: start the task there when you want it. Until it starts you can move it or take it off."
   * - That, and the line is paused
     - "Nothing on this line starts by itself, and it is paused. Resume it, then start the task there when you want it. Until it starts you can move it or take it off."

.. list-table:: The sheet, state by state
   :header-rows: 1
   :widths: 26 46 28

   * - State
     - What it says
     - What can be done
   * - Nothing is typed
     - nothing more; the main button cannot be used
     - type
   * - Being looked at
     - the button waits, "One moment"
     - go on typing
   * - It can be put there, and asks for nothing
     - nothing more
     - "Put it on the line"
   * - It asks for the passkey
     - beside the lock, one of: "It is bigger than the project’s own, so it needs your passkey." for a model or an effort; "This route has fewer checkpoints than the project’s own, so it needs your passkey."; for both "The route has fewer checkpoints and the model or the effort is bigger
       than the project’s own, so it needs your passkey."; "This model always needs your passkey." Then the warning, where the route has one
     - "Put it on the line", which leads to the passkey
   * - No passkey can be asked here
     - in the button's place why: "No passkey is registered for this page yet. Make one under “Who can sign”.", "This page has no secure connection, so it cannot ask for your passkey.", or, where the browser has none, the host's own sentence. Then "Run this line at the Mac:"
     - the line, with "Copy"; or pick what the project has
   * - Private words
     - the words marked in the field, and "There is something private in these words, such as an address or a key, so they cannot go on the line: it is kept with the project. Take out what is marked."
     - change them. What was marked is not kept in this tab
   * - A character that is no text, which a paste can bring
     - "There is a character in these words that cannot be sent. Type them again without it."
     - change them
   * - Too long, which a paste can be
     - "These words are too long: 2000 letters is the most. Shorten them.", and below the field how many are too many, "12 letters too many". Nothing that is pasted is cut, and the app says this by itself: such words are not sent, so they are not kept in this tab either
     - shorten them
   * - The very same words are on the line
     - "This task is on the line already, word for word. Change its words to add another."
     - change them, or close the sheet
   * - The first sentence is the name of another task there
     - nothing: the new one has a number behind its name, "Send the invoice again 2"
     - as above
   * - The task it was to stand behind has ended or was taken off
     - "The task it was to stand behind is not to come any more. Pick another place."
     - tap the place
   * - What was picked is not there any more
     - "What was picked cannot be picked any more. Look at the choices again."
     - tap the word
   * - The project cannot be read any more
     - "What a task in Billing works with cannot be read now. Look at it on the Mac."
     - wait: it is asked again with the next letter
   * - The Mac does not answer
     - the host's own sentence. What is typed and picked stays
     - it is asked again by itself
   * - Another change of this device is not over
     - "Another change is still being made. Wait until it is done."
     - tap again; what is typed stays

What is typed is kept in this tab until it is on the line, through a refusal, a closed sheet and a reload, but for words the Mac has not looked at yet and those it marked.

**From the tap to the end:**

.. list-table::
   :header-rows: 1
   :widths: 26 46 28

   * - State
     - What it says
     - What can be done
   * - Free, being written
     - "Writing it down."
     - wait. A second tap adds nothing
   * - The passkey
     - "Getting it ready to sign.", then "In Billing", "Your signature", what the project has, struck through, and what this task would have, in large letters, "A new feature, Fable, high effort"; "It is for this task alone: “Send the invoice again”. Without it, the task does not go on the line."; and the warning
     - "Use my passkey" (main), "Go back"
   * - The passkey did not fit
     - "This passkey did not fit. Nothing was signed. Try again."
     - try again, or go back
   * - The line moved meanwhile
     - nothing: the task goes to the place that was picked, as the line is then
     - (nothing)
   * - "Go back", or nobody signed in three minutes
     - "You went back. Nothing was changed.", "Nobody signed in time. Nothing was changed."
     - the sheet, with all that was typed
   * - It is not what was shown any more
     - what is so now, by the table above, else "Something changed since this was shown. Nothing was written. Look again first."
     - the sheet, looked at anew
   * - It could not be written
     - what is so now, by the table above, else "The task was not put on the line. Try again, or look at it on the Mac."
     - the sheet, with all that was typed
   * - The Mac stopped answering after the tap
     - "The Mac did not answer. Looking whether the change arrived there."; where the Mac knows of none "The Mac did not answer and knows of no new task. Look on the line before you add it again."
     - wait; it is never sent a second time by itself. The same words again are refused where they did arrive

**After it:** "Billing", "It is on the line", then where it stands and what comes of it, then "Done" (main), "Show it on the line", "Take it off again".

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Its place
     - What it says
   * - At the end
     - "“Send the invoice again” stands at the end, after 12 others.", "…, after 1 other.", or alone "“Send the invoice again” is the only task on the line."
   * - Next
     - "“Send the invoice again” comes next, after the task under way.", "… after the tasks under way.", or "“Send the invoice again” comes next."
   * - After one
     - "“Send the invoice again” stands behind “The new report” and waits until that has landed."
   * - It has started since
     - "“Send the invoice again” is under way."
   * - The line cannot be read, or the task is not at that place any more
     - "“Send the invoice again” was put on the line."
   * - Then, for each that is still to come
     - "It starts by itself when its turn comes.", or what is so instead, as the table above has it, without its last sentence

"Show it on the line" takes this sheet's place, so Back leads to the line. "Take it off again" opens the host's sheet, as on the line, and "Done" closes this one with the line behind it looked at anew. It is not there once the task has started, or while the line cannot be read; "Show it on the line" is.

Board 26 · A new conversation
-----------------------------

"New conversation" stands on a project's screen, after "Add a task". An app that was built without the tasks and conversations has no such button. It opens a sheet over the project's screen, which stands in the address, so Back closes it. Every sentence below comes from the Mac but
the names of the fields and rows, the buttons, and what the app says where the Mac does not answer.

1. "New conversation", and as the title "Open a new conversation?". The first line, by its state:

   .. list-table::
      :header-rows: 1
      :widths: 34 66

      * - State
        - What it says
      * - One can be opened
        - "It opens on the Mac, in the project’s main folder. It stands beside the line and is yours: its agent does nothing before you write to it." A first message is that, so it holds with one too
      * - The project cannot be read now
        - "Billing cannot be read now, so no conversation can be opened there from here. Look at it on the Mac." The project alone stands below it: no field, no row, no button. It is asked again by itself
      * - What it would work with cannot be read
        - "What a conversation in Billing works with cannot be read now, so none can be opened from here. Look at it on the Mac.", and the same
      * - Its agents work in a program Oracle does not open
        - "Oracle cannot open a conversation in Billing: its agents work in another program. Open one on the Mac.", and the same
      * - The project is gone
        - "This project is not here any more."

   Where only the project's line cannot be read a conversation can still be opened: it may be what puts the line right.
2. The project, by its name and colour. It is the one whose screen this is and is not picked here.
3. **Name,** one line of at most 60 letters. Left empty, it is named after the time.
4. **First message, if you like,** several lines, "Leave it empty to start without one". It takes 4000 letters, cuts nothing that is pasted, and says how many are left near the end, or how many are too many.
5. The row **Model,** "As the project has it: Opus", or what was picked. A tap opens the choices in the sheet's place: "Which model?", "Conversations in Billing run on Opus.", and where a bigger one can be picked "A bigger one spends more of the week’s budget, so it needs your passkey."; the project's own first, then
   from the smallest, each with what it means, "Smaller and faster." or "Bigger. It spends more of the week’s budget.", and the lock where it asks; of the picked one "This one asks for your passkey when you open the conversation."; "Take it" (main) and "Go back". Whichever is tapped, all that was typed is there and the keyboard is on the row again.
6. **What was looked at just now,** a sentence each (:ref:`below <oracle-app-new-conversation-checked>`).
7. "Exact command and folder", folded. The exact command has "Copy", which runs nothing; where the browser has no clipboard the line is marked.
8. "Open the conversation" (main), "Go back", which closes the sheet.

.. _oracle-app-new-conversation-checked:

**What was looked at.** The Mac looks at each pause in typing and at each pick, also with nothing typed:

.. list-table::
   :header-rows: 1
   :widths: 44 56

   * - What is so
     - What it says
   * - *The name*
     - "It will go by “Billing look at the slow report”." That is what every list of the app calls it once it is open: the project's name and yours, in plain letters and digits. So it is until it has a task; then it goes by the task's title
   * - another one has that name
     - "“Billing look at the slow report” is taken, so it will go by “Billing look at the slow report 2”."
   * - *Others in the project,* those of its tasks among them
     - "One conversation is already open in Billing.", "3 conversations are already open in Billing.", or "The Mac knows of no other open conversation in Billing."
   * - *The line,* where nothing is under way
     - "While yours is open, the line there starts nothing new, unless work done in it has landed."
   * - nor is one, and others are open
     - "While yours is open, the line there starts nothing new, unless work done in it or in another open one has landed."
   * - a task is under way, one begun by hand among them whose conversation is open
     - "Yours holds up neither the task under way nor those that follow right behind it. Once none is under way, the line there starts nothing new while yours is open, unless work done in it has landed."; of several "neither the tasks under way nor those …"
   * - its tasks take parallel tracks
     - "Parallel tracks are switched on there. Once its agent has changed a file, a task that needs that file waits, and so does one whose files are not known."
   * - nothing there starts by itself, and no parallel tracks are on
     - "Nothing on the line there starts by itself, so yours holds up nothing."
   * - the line cannot be read
     - "What the line there does meanwhile cannot be told now."
   * - *The main folder*
     - "The main folder has no unsaved changes.", "The main folder has 1 unsaved change.", "The main folder has 3 unsaved changes.", or "It cannot be told whether the main folder has unsaved changes."

None of these keeps it from being opened. The sentences on the line say what yours does to it, and never that a task will start: a paused line starts nothing either way.

.. list-table:: The sheet, state by state
   :header-rows: 1
   :widths: 26 46 28

   * - State
     - What it says
     - What can be done
   * - Being looked at
     - the button waits, "One moment"
     - go on typing
   * - It can be opened, and asks for nothing
     - what was looked at
     - "Open the conversation"
   * - It asks for the passkey
     - beside the lock: "It is bigger than the project’s own, so it needs your passkey.", or "This model always needs your passkey."
     - "Open the conversation", which leads to the passkey
   * - No passkey can be asked here
     - in the button's place why, the sentences of a new task, then "Run this line at the Mac:"
     - the line, with "Copy"; or pick what the project has
   * - Private words in the message
     - the words marked in the field, and "There is something private in these words, such as an address or a key. A first message can be read in the Mac’s list of programs, so these cannot be one. Take out what is marked, or write them once the conversation is open."
     - change them. What was marked is not kept in this tab
   * - Private words in the name
     - the same marks, and "There is something private in the name, such as an address or a key, and every list on the Mac shows it. Take out what is marked."
     - change it, as above
   * - The message is too long, which a paste can be
     - "This message is too long: 4000 letters is the most. Shorten it, or write the rest once the conversation is open.", and below the field how many are too many. The app says it by itself and does not send such a message
     - shorten it
   * - A character that is no text, which a paste can bring
     - "There is a character in these words that cannot be sent. Type them again without it."
     - change them
   * - The message begins like a command: a stroke, a dash, or what the agent's program takes for one, also behind signs nobody can see
     - "The agent would take the beginning of this message for a command. Begin with a word."
     - change it
   * - The name is too long. The field takes no more than 60 letters, so only a request sent by hand meets this
     - "This name is too long: 60 letters is the most. Shorten it."
     - shorten it
   * - The name has no letter from a to z and no digit
     - "The name needs a letter from a to z or a digit."
     - change it, or leave it empty
   * - The name reads like a command or an id
     - "This name reads like a command or an id, so no list here could show it. Take other words."
     - change it, or leave it empty
   * - What was picked is not there any more
     - "What was picked cannot be picked any more. Look at the choices again."
     - tap the row
   * - The project cannot be read any more
     - "What a conversation in Billing works with cannot be read now. Look at it on the Mac."
     - wait: it is asked again with the next letter
   * - The Mac does not answer
     - the host's own sentence. What is typed and picked stays
     - it is asked again by itself
   * - Another change of this device is not over
     - "Another change is still being made. Wait until it is done."
     - tap again; what is typed stays

What is typed is kept in this tab until the conversation is opened, through a refusal, a closed sheet and a reload, each project's for itself, but for words the Mac has not looked at yet and those it marked. A reload right after the tap goes on with what was begun.

**From the tap to the end:**

.. list-table::
   :header-rows: 1
   :widths: 26 46 28

   * - State
     - What it says
     - What can be done
   * - Free, being opened
     - "Opening it on the Mac." It takes up to twenty seconds
     - wait. A second tap opens no second one
   * - The passkey
     - "Getting it ready to sign.", then "In Billing", "Your signature", what the project has, struck through, and what this one would have, in large letters, "Fable, high effort"; "It is for this conversation alone: “Billing look at the slow report”. Without it, the conversation does not open."; and with a message "It begins with your message:" and all of it
     - "Use my passkey" (main), "Go back"
   * - The passkey did not fit
     - "This passkey did not fit. Nothing was signed. Try again."
     - try again, or go back
   * - "Go back", or nobody signed in three minutes
     - "You went back. Nothing was changed.", "Nobody signed in time. Nothing was changed."
     - the sheet, with all that was typed
   * - The name was taken meanwhile
     - "Another conversation took that name. Nothing was opened. Look at the new one first."
     - the sheet, looked at anew, with the name it would have now
   * - It is not what was shown any more
     - what is so now, by the table above, else "Something changed since this was shown. Nothing was opened. Look again first."
     - the same
   * - It did not open
     - what is so now, by the table above, else "The conversation did not open. Try again, or open one on the Mac." A signature is spent by then, so a bigger model asks once more
     - the sheet, with all that was typed
   * - The command failed, and one of that name is open all the same
     - "A conversation of that name is open on the Mac. Look under “Leftovers” before you open another one."
     - look there
   * - The Mac stopped answering after the tap
     - "The Mac did not answer. Looking whether the conversation opened there."; where the Mac knows of none "The Mac did not answer and knows of no new conversation. Look under “Leftovers” before you open another one."
     - wait; it is never sent a second time by itself
   * - Oracle started anew between the look and the tap
     - "What was shown is not known here any more. Nothing was opened. Try again."
     - the sheet, looked at anew
   * - Oracle started anew after the tap
     - "It is not known here any more whether the conversation opened. Look under “Leftovers” before you open another one." One that still waited for the passkey is among your calls as a sign-off
     - look there

**After it:** "Billing", and by how it stands:

.. list-table::
   :header-rows: 1
   :widths: 20 52 28

   * - Title
     - What it says
     - What can be done
   * - "It is opening"
     - "“Billing look at the slow report” opens on the Mac now." "As soon as it is there you can open it from here."
     - "Open the conversation" (main) waits, "One moment"; "Done"
   * - "It is open"
     - "“Billing look at the slow report” is open on the Mac."
     - "Open the conversation" (main), which takes this sheet's place, so Back leads to the project; "Done"
   * - "It is not to be seen"
     - "“Billing look at the slow report” was opened, and cannot be seen from here. Look at it on the Mac: it may wait there for a login, or for your word that it may work in that folder." So it is after a minute. Where it was seen before, so that it was closed since or its task went on in another conversation, it only says "Look at it on the Mac." It is looked for all the while. Where Oracle started anew meanwhile it is the sentence for that, from the table above
     - "Done" (main)

**Where the app is closed right after the tap** the conversation opens all the same. Until it has a task it is under "Leftovers", and then on its task's stop. What was typed is still in the sheet, if this tab comes back: whoever opens it a second time is told that the name is taken and how many conversations are open there.
