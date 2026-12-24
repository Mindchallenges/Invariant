import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { registry } from "../plugins/registry";
import "../ui/generated/tokens.css";
import "../ui/base.css";
import { THEME_COLOR } from "../ui/generated/look";
import { WORDS } from "../ui/words";
import { Frame } from "./Frame";
import { contributionsOf, installedOf, tabsOf } from "./pages";

const plugins = installedOf(registry);

export const metadata: Metadata = {
  title: { default: WORDS.title, template: `%s · ${WORDS.title}` },
  // Today's page serves it; without one a browser asks for an address nobody has.
  icons: { icon: "/icon-192.png" },
  robots: { index: false, follow: false },
  // A figure or a name in the text is never a telephone number.
  formatDetection: { telephone: false, date: false, email: false, address: false },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  colorScheme: "light dark",
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: THEME_COLOR.light },
    { media: "(prefers-color-scheme: dark)", color: THEME_COLOR.dark },
  ],
};

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Frame tabs={tabsOf(plugins)} installed={contributionsOf(plugins)}>
          {children}
        </Frame>
      </body>
    </html>
  );
}
