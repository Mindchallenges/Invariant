import { type ComponentProps, Fragment, type ReactNode, createContext, startTransition, useContext, useEffect, useState } from "react";
import { onTestFinished, vi } from "vitest";
import { pathOf } from "../src/entities/screens";

/** Where the browser stands, as one value: the hooks and the page that is drawn are read from the same one. */
interface Place {
  readonly pathname: string;
  readonly search: string;
}

const placeNow = (): Place => ({ pathname: window.location.pathname, search: window.location.search });

const AtPlace = createContext<Place | null>(null);

function usePlace(): Place {
  const place = useContext(AtPlace);
  if (place === null) throw new Error("no router around this");
  return place;
}

const followers = new Set<() => void>();
const moved = () => {
  for (const follow of [...followers]) follow();
};

/** What the app asks of its router. Each is a step of the browser's own history, which tells the router. */
export const router = {
  push: vi.fn((href: string) => window.history.pushState(null, "", href)),
  replace: vi.fn((href: string) => window.history.replaceState(null, "", href)),
  prefetch: vi.fn(),
};

/** In place of `next/navigation`: Next.js runs its own only in a page it has built. */
export const navigation = {
  usePathname: () => usePlace().pathname,
  useSearchParams: () => new URLSearchParams(usePlace().search),
  useRouter: () => router,
  notFound: (): never => {
    throw new Error("not found");
  },
};

/** In place of `next/link`, for the same reason. A tap that something else has taken leads nowhere. */
export function Link({ href, prefetch: _prefetch, onClick, ...rest }: ComponentProps<"a"> & { href: string; prefetch?: boolean }) {
  return (
    <a
      href={href}
      {...rest}
      onClick={(event) => {
        onClick?.(event);
        if (event.defaultPrevented) return;
        event.preventDefault();
        router.push(href);
      }}
    />
  );
}

/**
 * The browser at an address, for one test, with a router that follows its history:
 * every step of the app's own through it, and Back and Forward, as Next.js follows them.
 */
export function openAt(address: string): void {
  window.history.pushState(null, "", address);
  vi.clearAllMocks();
  const { history } = window;
  for (const step of ["pushState", "replaceState"] as const) {
    const own = History.prototype[step];
    history[step] = (...how) => {
      own.apply(history, how);
      moved();
    };
  }
  window.addEventListener("popstate", moved);
  onTestFinished(() => {
    window.removeEventListener("popstate", moved);
    Reflect.deleteProperty(history, "pushState");
    Reflect.deleteProperty(history, "replaceState");
    history.replaceState(null, "", "/");
  });
}

interface RoutedProps {
  /** What stands at each path, made once, as the exported pages are. */
  readonly pages: ReadonlyMap<string, ReactNode>;
  /** What stands around every page. */
  readonly around: (page: ReactNode) => ReactNode;
}

/**
 * The page at the browser's address, in what stands around it. A move is a transition, as in
 * Next.js: what React then does after the drawing, it does after the browser has painted it.
 */
export function Routed({ pages, around }: RoutedProps) {
  const [place, setPlace] = useState(placeNow);
  useEffect(() => {
    const follow = () => startTransition(() => setPlace(placeNow()));
    followers.add(follow);
    return () => void followers.delete(follow);
  }, []);
  const path = pathOf(place.pathname);
  // Two addresses may have the same screen. The router draws each as a page of its own.
  const page = <Fragment key={path}>{pages.has(path) ? pages.get(path) : `no page at ${path}`}</Fragment>;
  return <AtPlace.Provider value={place}>{around(page)}</AtPlace.Provider>;
}
