"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { type ReactNode, Suspense, useEffect, useLayoutEffect, useMemo, useState } from "react";
import { hrefOf, pathOf } from "../entities/screens";
import { Header } from "../ui/Header";
import { BUILD } from "../ui/generated/build";
import { HostProvider, type Installed, usePoll } from "../ui/host";
import { ActionSheet } from "../ui/parts/ActionSheet";
import { Calling } from "../ui/parts/Calling";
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

interface FrameProps {
  readonly tabs: readonly TabPlace[];
  readonly installed: Installed;
  readonly children: ReactNode;
}

/** What stands around every screen: the header, and the ports the screens are lent. */
export function Frame({ tabs, installed, children }: FrameProps) {
  const router = useRouter();
  const [app] = useState(() =>
    compose(
      BUILD,
      {
        go: (screen, query) => router.push(hrefOf(screen, query)),
        instead: (screen, query) => router.replace(hrefOf(screen, query)),
      },
      installed,
    ),
  );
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
      </Suspense>
      <Header tabs={drawn} state={usePoll(app.meta)} clock={app.host.clock} />
      <Calling calls={app.calls} />
      <main>{children}</main>
      <ActionSheet />
    </HostProvider>
  );
}
