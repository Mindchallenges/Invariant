import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { registry } from "../../plugins/registry";
import { ScreenPath } from "../../ui/host";
import { WORDS } from "../../ui/words";
import { installedOf, pagesOf } from "../pages";

/** An address the registry does not have is no page, today and after a plug-in goes. */
export const dynamicParams = false;

interface Asked {
  readonly params: Promise<{ readonly screen?: string[] }>;
}

const pages = pagesOf(installedOf(registry));

const pageAt = async ({ params }: Asked) => {
  const path = ((await params).screen ?? []).join("/");
  return { path, page: pages.find((page) => page.path === path) };
};

export function generateStaticParams(): { screen: string[] }[] {
  const paths = pages.length > 0 ? pages.map((page) => page.path) : [""];
  return paths.map((path) => ({ screen: path === "" ? [] : path.split("/") }));
}

export async function generateMetadata(asked: Asked): Promise<Metadata> {
  const { page } = await pageAt(asked);
  return page === undefined ? {} : { title: page.title };
}

export default async function Page(asked: Asked) {
  const { path, page } = await pageAt(asked);
  if (page !== undefined) {
    return (
      <ScreenPath value={path}>
        <page.View />
      </ScreenPath>
    );
  }
  if (path !== "") notFound();
  return <p>{WORDS.nothingInstalled}</p>;
}
