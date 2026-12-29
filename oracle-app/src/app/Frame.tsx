"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { type ReactNode, type RefObject, Suspense, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { hrefOf, pathOf } from "../entities/screens";
import { Header } from "../ui/Header";
import { BUILD } from "../ui/generated/build";
import { HostProvider, type Installed, usePoll } from "../ui/host";
import { ActionSheet } from "../ui/parts/ActionSheet";
import { Calling } from "../ui/parts/Calling";
import type { Navigation } from "../use-cases/ports";
import { compose } from "./compose";
import type { TabPlace } from "./pages";

/**
 * Hands on where the router stands. Apart, because an exported page knows no query,
 * and Next.js leaves out of it all that asks, up to the next Suspense. In a layout
 * effect, so that a screen has its query before the browser paints it.
 */
function Query({ path, moved }: { path: string; moved: (path: string, query: string) => void }) {
  const query = useSearchParams().toString();
  useLayoutEffect(() => moved(path, query), [moved, path, query]);
  return null;
}

/**
 * Has the router keep the page of an address somebody came to, so that it can be opened again without
 * asking the Mac for it (DEC_ADR_050_I4). An exported page is kept only where it was fetched ahead,
 * and by its whole address. In an effect, so after the screen has asked for its own answer.
 */
function Kept({ path, led }: { path: string; led: RefObject<string | null> }) {
  const { prefetch } = useRouter();
  const query = useSearchParams();
  const before = useRef<string | null>(null);
  useEffect(() => {
    const address = hrefOf(path, Object.fromEntries(query));
    // Another query alone is the open screen's own writing, a sheet over it or a word that is
    // searched for, and asks for no page: unless the app led there.
    if (before.current !== path || led.current === address) prefetch(address);
    before.current = path;
  }, [prefetch, path, query, led]);
  return null;
}

interface FrameProps {
  readonly tabs: readonly TabPlace[];
  readonly installed: Installed;
  readonly children: ReactNode;
}

/** What stands around every screen: the header, and the ports the screens are lent. */
export function Frame({ tabs, installed, children }: FrameProps) {
  const router = useRouter();
  /** The address the app led to last. */
  const led = useRef<string | null>(null);
  const [app] = useState(() => {
    const lead = (way: "push" | "replace"): Navigation["go"] => (screen, query) => {
      led.current = hrefOf(screen, query);
      router[way](led.current);
    };
    return compose(BUILD, { go: lead("push"), instead: lead("replace") }, installed);
  });
  useEffect(() => app.run(), [app]);
  const here = pathOf(usePathname() ?? "");
  const drawn = useMemo(
    () =>
      tabs.map(({ title, path, pages }) => ({
        title,
        href: hrefOf(path),
        current: pages.includes(here),
      })),
    [tabs, here],
  );
  return (
    <HostProvider value={app.host}>
      <Suspense fallback={null}>
        <Query path={here} moved={app.moved} />
        <Kept path={here} led={led} />
      </Suspense>
      <Header tabs={drawn} state={usePoll(app.meta)} clock={app.host.clock} />
      <Calling calls={app.calls} />
      <main>{children}</main>
      <ActionSheet />
    </HostProvider>
  );
}
