import type { Cancel } from "../use-cases/ports";

/**
 * Hears the service worker name an address, `{opens: "/task/…"}`: a notice was
 * tapped while the app is open. Without a worker there are no notices either.
 */
export function onCalled(then: (address: string) => void): Cancel {
  // Left out by a browser on a page that came over plain HTTP.
  const worker = "serviceWorker" in navigator ? navigator.serviceWorker : undefined;
  if (worker === undefined) return () => undefined;
  const heard = ({ data }: MessageEvent<{ readonly opens?: unknown } | null>) => {
    if (typeof data?.opens === "string") then(data.opens);
  };
  worker.addEventListener("message", heard);
  // What came before anybody listened waits for this.
  worker.startMessages();
  return () => worker.removeEventListener("message", heard);
}
