# The documentation

Every project invariant manages keeps its documents in one shape: short pages,
sorted by the question they answer, with the same look everywhere (ADR-047).
This page says where a text goes, how long a page may be, and which command
does what.

```
docs/
├── architecture/
│   ├── index.rst           the way in: every level and its question
│   ├── system/             the whole
│   ├── subsystems/         its big parts
│   ├── components/         the parts of those
│   ├── domains/            ┐
│   ├── functions/          │ the same system,
│   ├── interfaces/         │ looked at from
│   ├── hardware/           │ five other sides
│   └── deployment/         ┘
├── decisions/
│   ├── ADR-012-….rst       a decision record
│   └── ADR-012/            its decisions, once the record is long
└── backlog/
    ├── index.rst           what is open
    └── BUG_101.rst         several items, named after the first
```

## Where a text goes

A level is a question and a folder. Ask which question the text answers. A text
that answers two belongs on two pages.

| Folder | The question its pages answer | In a weather station, say |
|---|---|---|
| `system` | What is it, who uses it and what is around it? | it measures the weather and shows it on a page |
| `subsystems` | Which big parts is it made of, and who may call whom? | measuring, storing, showing |
| `components` | What does this one part own, and what does it never do? | the store keeps the readings and never draws one |
| `domains` | What does it keep track of, in which states, by which rules? | a reading: new, checked, stored |
| `functions` | What does it do, from start to end, across the parts? | how a reading gets from the sensor to the page |
| `interfaces` | Where does something outside meet it? | the page, a command, the settings file |
| `hardware` | What does it run on, or talk to? | the board and its temperature sensor |
| `deployment` | Where does each part run, and how does it get there? | measuring on the board, the page on a server |

Only `system` is required. Every other level appears with its first page, so no
page is ever empty. A folder may hold folders, such as `functions/readings/`.
Once your project uses the levels, `docs.page_level` stops a new architecture
page that lies on none of them. A page that was there before is left alone.

A page says what is. It describes its one subject as it stands today; what was
built when is the decision record's and git's.

## How long a page may be

At most 500 lines. The number is `docs.pages.max_lines` in the settings, and null
turns the limit off. `docs.page_size` checks every page a change touches when the
change lands. It stops the landing in the `standard` and `strict` profiles and
warns in `loose`. A page passes when

- it is not over the limit,
- it was longer before and did not grow, so an old long page stops nobody,
- it holds one decision or one work item and nothing else, or
- invariant writes it.

This rule and `docs.page_level` start once every level your project requires has
a page, which by default means one under `system/`. Until you have sorted your
pages they stop nothing, and `invariant docs assess` still names the long ones.
Raising the limit or lowering either rule is your decision, never an agent's.

### When a page is full

| The page | What cuts it |
|---|---|
| an architecture page | `invariant docs move <plan.yaml>` |
| a decision record | `invariant docs decision split <ADR-nnn>` |
| a backlog in one file | `invariant item migrate --to sphinx_needs --path <folder>` |
| a page of a backlog folder | nothing to do: the next item command on it cuts it |
| a Markdown page | you do, by hand; or make it reStructuredText first, with `invariant docs migrate prose <file>` |

## A new page

```bash
invariant docs page new component "Reading store"
invariant docs page new function "Show a reading" --in readings
```

The page starts from its level's pattern: the question, one need with an id, what
to say, and the kind of drawing that fits. The command lists it in the level's
index, which it writes with the first page. It refuses a level your project does
not have, and a page that is there already.

## Moving text

`docs move` cuts old pages into pieces and puts them on new ones. A plan says
which piece goes where. This one takes a whole overview page apart:

```yaml
version: 1
pages:
  - page: system/index                # paths under paths.docs, no suffix
    title: Weather station
    pieces:
      - {from: overview, section: Architecture overview}
      - {from: overview, section: Layers, whole: true}
  - page: components/{name}           # a page for every need that matches
    needs: {from: overview, ids: "COMP_*"}
  - page: functions/show-a-reading
    pieces:
      - {from: overview, section: How a reading is shown, whole: true}
drop:                                 # a heading with nothing left under it
  - {from: overview, section: Component responsibilities}
```

A piece is a `section` (its own text, or with `whole: true` everything under it),
a run of a section's paragraphs (`text:` its first words, `until:` the first
words after it), or a `need` by its id.

```bash
invariant docs move plan.yaml --dry-run     # what it would write
invariant docs move plan.yaml
```

Every line of an old page has to be placed, once. The command builds the new
pages in memory, reads them back and compares: the same lines, needs, options and
labels. If anything is missing, doubled or changed, or a new page is over the
limit, it says so and writes nothing.

To cut one page and keep it where it is, name it among the new pages too:

```yaml
version: 1
pages:
  - page: components/rain-gauge             # stays, and lists what left it
    pieces:
      - {from: components/rain-gauge, section: Rain gauge, whole: true}
  - page: components/rain-gauge-frost
    pieces:
      - {from: components/rain-gauge, section: When it freezes}
```

## Long decision records

```bash
invariant docs decision split ADR-012
invariant docs decision split --all         # every record over the limit
```

The record keeps its page, its number, the list of its decisions and its table of
increments. The decisions move to pages in a folder beside it, as many on each as
fit; one that is longer than the limit gets a page to itself. Its longer notes
follow when the record is still too long without them.

## The backlog

A new project's backlog is a folder. You never pick a page there: a new item goes
on the last page of its kind, and the command that makes a page too long starts
the next one. A page is named after its first item, so `BUG_108` is on the page
with the highest number that is not above 108.

A backlog in one file moves with

```bash
invariant item migrate --to sphinx_needs --path docs/backlog
```

Every item has to read back as it was, or nothing is written. Then set `items.path`
to the folder, as the output says.

## The look

```bash
invariant docs theme
invariant docs theme --check
```

This writes the look every project shares, light and dark, into `_theme/invariant/`
of the docs project and names the lines your `conf.py` needs. It never edits
`conf.py`. `--check` writes nothing and says whether the look is absent, current,
older or changed. A file you changed yourself is kept unless you pass `--force`.

## What is not in order yet

```bash
invariant docs assess
```

It changes nothing. It lists every page over the limit, the longest first, a
required level with no page, each architecture page on no level, missing sections
and broken links. `invariant doctor` shows the first few.

A project that has not been split yet takes these steps, in a session of its own:

1. `invariant docs assess`, to see what is long and what lies on no level.
2. Write a plan and run `docs move`, first with `--dry-run`.
3. `invariant docs decision split --all`, then `item migrate` for the backlog.
4. `invariant docs theme`, and add the lines it names to `conf.py`.
5. `invariant docs build`, which has the last word.

## Levels of your own

`docs.levels` replaces the eight. Each entry needs an `id` and a `folder`. What it
leaves out comes from the default level of that id.

```yaml
docs:
  levels:
    - {id: system, folder: system}
    - {id: component, folder: parts, title: Parts}
    - id: safety
      folder: safety
      question: What can go wrong, and what stops it?
      required: true
```

[Configuration](configuration.md#documentation) has the other keys and what is
refused.

## When a page moves

Links keep working. The old page stays at its address as a signpost: each of its
headings, still an anchor, and the page its text is on now. Ids and labels move
with their text, so a link to a need or a label finds it wherever it is.

A signpost describes nothing. Reading one does not count as reading the
architecture, and changing one does not count as updating it. Point new links at
the new page.

Where a rule of your guidelines watches the old page, the plan says what is
watched from then on, under `watch:`. The command refuses a plan that would leave
moved text unwatched.
