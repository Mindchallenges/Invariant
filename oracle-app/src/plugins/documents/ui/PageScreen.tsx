"use client";

import { type ReactNode, type RefObject, useCallback, useDeferredValue, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { DocumentBlocks, ScreenLink, Sheet, classes, useHere, useHost, useRoomBeside, useRunning, useSender } from "../../../sdk";
import type { Leaf, PageRead } from "../entities/contract";
import { type Where, isSameText, nameOf, queryOf } from "../entities/where";
import { createLooking } from "../use-cases/looking";
import { type Reading, type ReadingState, createReading } from "../use-cases/reading";
import { Article } from "./Article";
import { Beside, BesideColumn, BesideWays, useAsked, useTop } from "./Beside";
import { Contents } from "./Contents";
import styles from "./PageScreen.module.css";
import { PlaceRows } from "./HitRows";
import { Titled } from "./NoteMark";
import { Problem } from "./Problem";
import { Search } from "./Search";
import { type Open, OpenProvider, To } from "./To";
import { LENT, useWhere } from "./library";
import { Way } from "./Way";
import small from "./Way.module.css";
import { WORDS } from "./words";
import { usePlaces } from "./places";

/** From this many pixels on the chapters, a text of its full measure and the notes stand beside each other. */
const THREE = 1280;

/** A document, read like a book (board 11), or a task's draft of it (board 13). */
export function PageScreen() {
  const where = useWhere();
  if (where === undefined) return <p role="status">{WORDS.opening}</p>;
  if (where === null) {
    return (
      <>
        <p>{WORDS.nowhere}</p>
        <ToLibrary />
      </>
    );
  }
  // A need asked for by itself has a drawing of its own, so it is another page to open.
  return <OneText key={`${nameOf(where)} ${where.need}`} where={where} />;
}

const ToLibrary = () => (
  <ScreenLink screen="documents" className={small.way}>
    {WORDS.books}
  </ScreenLink>
);

type Found = ReadingState & { readonly page: PageRead };
const isFound = (state: ReadingState): state is Found => state.page !== null;

function OneText({ where }: { where: Where }) {
  const { reading, state: latest } = useReading(where);
  const here = useHere();
  // A part of a long page is much to draw: a finger that scrolls meanwhile goes first.
  const state = useDeferredValue(latest);
  const { page } = state;
  // The place the address was given last; one that comes from elsewhere is a move.
  const said = useRef(where.place);
  const now = useRef(where);
  useEffect(() => {
    now.current = where;
    if (where.place === said.current) return;
    said.current = where.place;
    reading.to(where.place);
  }, [where, reading]);

  const go = useCallback(
    (to: Where) => {
      const isHere = isSameText(to, now.current) && (to.need === null || to.need === now.current.need);
      // The drawing that was asked for stays while one moves about its page.
      here.push(queryOf(isHere ? { ...to, need: now.current.need } : to));
      if (!isHere) return;
      said.current = to.place;
      reading.to(to.place);
    },
    [reading, here],
  );
  const open = useMemo<Open>(() => ({ where, go }), [where, go]);

  const onRest = useCallback(
    (at: Parameters<Reading["at"]>[0]) => {
      const place = reading.at(at);
      if (place === said.current) return;
      said.current = place;
      here.replace(queryOf({ ...now.current, place }));
    },
    [reading, here],
  );
  const [text, title] = [useRef<HTMLDivElement>(null), useRef<HTMLHeadingElement>(null)];
  useLooking(page);
  if (!isFound(state)) return <Waiting state={state} />;
  return (
    <OpenProvider value={open}>
      <Beside key={state.page.page} page={state.page} parts={state.parts}>
        <Laid where={where} page={state.page} title={title} state={state} reading={reading}>
          <Article text={text} state={state} onMore={reading.more} />
        </Laid>
      </Beside>
      <Places text={text} title={title} state={state} onRest={onRest} />
    </OpenProvider>
  );
}

/** After the text it holds in place: React has put that in the page by then. */
function Places({ text, title, state: { aim, parts }, onRest }: {
  text: RefObject<HTMLDivElement | null>;
  title: RefObject<HTMLHeadingElement | null>;
  state: ReadingState;
  onRest: Parameters<typeof usePlaces>[0]["onRest"];
}) {
  usePlaces({ text, title, aim, parts, onRest });
  return null;
}

function Waiting({ state: { problem } }: { state: ReadingState }) {
  return (
    <>
      <ToLibrary />
      {problem === null ? <p role="status">{WORDS.opening}</p> : <Problem why={problem} />}
    </>
  );
}

function useReading(where: Where) {
  const { reader, clock } = useHost();
  const [reading] = useState(() => createReading({ reader, clock, front: LENT.front, spots: LENT.spots }, where));
  useRunning(reading);
  useEffect(() => {
    // The browser puts a page where it was as soon as it can; this knows better.
    const before = history.scrollRestoration;
    history.scrollRestoration = "manual";
    return () => {
      history.scrollRestoration = before;
    };
  }, []);
  return { reading, state: useSyncExternalStore(reading.watch, reading.state, reading.state) };
}

/** Notes that the page was looked at, and names the browser's tab after it. */
function useLooking(page: PageRead | null) {
  const { clock } = useHost();
  const sender = useSender();
  const [looking] = useState(() => createLooking(sender, clock, LENT.front));
  const { project, page: name, edition, title } = page ?? {};
  const isDraft = page?.draft?.showing === true;
  useEffect(() => {
    if (title !== undefined) document.title = title;
  }, [title]);
  useEffect(() => {
    const isOne = project !== undefined && name !== undefined && edition !== undefined && !isDraft;
    looking.at(isOne ? { project, page: name, edition } : null);
    return looking.leave;
  }, [looking, project, name, edition, isDraft]);
}

interface LaidProps {
  readonly where: Where;
  readonly page: PageRead;
  readonly title: RefObject<HTMLHeadingElement | null>;
  readonly state: ReadingState;
  readonly reading: Reading;
  readonly children: ReactNode;
}

function Laid({ where, page, title, state, reading, children }: LaidProps) {
  const [room, isWide] = [useRoomBeside(), useRoomBeside(THREE)];
  const [sheet, setSheet] = useState<"chapters" | "search" | null>(null);
  const close = () => setSheet(null);
  return (
    <div className={styles.whole}>
      {room && (
        <nav className={styles.beside} aria-label={WORDS.chapters}>
          <ToLibrary />
          <div className={styles.scrolls}>
            <Contents where={where} page={page} />
          </div>
        </nav>
      )}
      <article className={styles.page}>
        <div className={styles.ways}>
          {!room && <ToLibrary />}
          {!room && <Way onClick={() => setSheet("chapters")}>{WORDS.chapters}</Way>}
          {page.parts > 1 && <Way onClick={() => setSheet("search")}>{WORDS.searchPage}</Way>}
          {!isWide && <BesideWays />}
          {state.left !== null && <Way onClick={reading.resume}>{WORDS.goOn}</Way>}
        </div>
        <Head page={page} title={title} />
        <Banner where={where} page={page} />
        {children}
        <DocumentBlocks project={page.project} page={page.page} />
        <Around where={where} page={page} />
        {state.newer && (
          <div className={classes(styles.banner, styles.newer)} role="status">
            <span>{WORDS.newer}</span>
            <Way onClick={reading.renew}>{WORDS.showNewer}</Way>
          </div>
        )}
      </article>
      {isWide && <BesideColumn />}
      {sheet === "chapters" && (
        <Sheet over={page.name} title={WORDS.chapters} onClose={close}>
          <nav aria-label={WORDS.chapters}>
            <Contents where={where} page={page} onGo={close} />
          </nav>
        </Sheet>
      )}
      {sheet === "search" && <SearchPage where={where} page={page} onClose={close} />}
    </div>
  );
}

function Head({ page, title }: { page: PageRead; title: RefObject<HTMLHeadingElement | null> }) {
  return (
    <header className={styles.head}>
      <p className={styles.over}>{page.over}</p>
      <Titled section={useTop()}>
        <h2 ref={title} tabIndex={-1} className={styles.title}>
          {page.title}
        </h2>
      </Titled>
      {page.line !== "" && <p className={styles.line}>{page.line}</p>}
      <p className={styles.line}>{useAsked(page)}</p>
      {page.older !== null && <p className={styles.line}>{page.older}</p>}
      {page.missing !== null && <p className={styles.line}>{page.missing}</p>}
    </header>
  );
}

/** A task is changing this page: its draft is one tap away, and so is the way back. */
function Banner({ where, page: { page, draft } }: { where: Where; page: PageRead }) {
  if (draft === null) return null;
  const isAsked = where.draft !== null;
  const to: Where = { ...where, page, need: null, draft: isAsked ? null : draft.session };
  return (
    <div className={styles.banner} role="status">
      <span>
        {draft.says} {draft.why}
      </span>
      <To to={to} className={small.way}>
        {isAsked ? WORDS.showLanded : WORDS.showDraft}
      </To>
    </div>
  );
}

/** The page before this one and the one after, as a book has them. */
function Around({ where, page: { before, after } }: { where: Where; page: PageRead }) {
  if (before === null && after === null) return null;
  const one = (leaf: Leaf | null, says: string) =>
    leaf !== null && (
      <To to={{ ...where, page: leaf.page, need: null, place: null }} className={styles.next}>
        <span className={styles.small}>{says}</span>
        {leaf.title}
      </To>
    );
  return (
    <nav className={styles.around} aria-label={WORDS.aroundPage}>
      {one(before, WORDS.before)}
      {one(after, WORDS.after)}
    </nav>
  );
}

/** The browser's own search sees only what is on the screen's parts; the Mac sees the page. */
function SearchPage({ where, page, onClose }: { where: Where; page: PageRead; onClose: () => void }) {
  const [words, setWords] = useState("");
  const within = useMemo(() => ({ project: where.project, page: page.page }), [where.project, page.page]);
  return (
    <Sheet over={page.title} title={WORDS.searchPage} onClose={onClose}>
      <Search label={WORDS.searchPage} words={words} onWords={setWords} within={within}>
        {(rows) => <PlaceRows rows={rows} onGo={onClose} />}
      </Search>
    </Sheet>
  );
}
