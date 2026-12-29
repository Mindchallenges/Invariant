import { useEffect } from "react";
import type { Bytes, Route } from "../src/sdk/entities";
import { definePlugin, useHere, useHost, useQuery, useSender } from "../src/sdk";

type Query = Readonly<Record<string, string>> | null;

/** What each drawing of a probe was told, in order: which screen it was, and the query it saw. */
export const told: { readonly screen: string; readonly query: Query }[] = [];

const getProbe: Route<null, unknown> = { method: "GET", path: "/api/v1/probe" };

/** A picture, which comes without the reader. */
const getFile: Route<null, Bytes> = { method: "GET", path: "/api/v1/probe/file" };

/** Something a user does, in no feature's name. */
const postProbe: Route<null, unknown> = { method: "POST", path: "/api/v1/probe" };

const SCREENS = ["probe", "probe-two"] as const;

/** A screen that notes what it is told and reads by it, as every screen reads by its query. */
const probe = (screen: string, other: string) =>
  function View() {
    const query = useQuery();
    told.push({ screen, query });
    const { reader, files, navigation } = useHost();
    const [here, sender] = [useHere(), useSender()];
    useEffect(() => {
      if (query !== null) void reader.read(getProbe, { query: { screen, ...query } });
    }, [reader, query]);
    return (
      <>
        <p>{query === null ? "reading" : `${screen} is told ${JSON.stringify(query)}`}</p>
        <button onClick={() => navigation.go(other, { of: other })}>To the other</button>
        <button onClick={() => navigation.go(screen, { of: "next" })}>To the next</button>
        <button onClick={() => here.push({ ...query, more: "1" })}>More</button>
        <button onClick={() => void files.read(getFile)}>Look at a picture</button>
        <button onClick={() => void sender.send(postProbe, null)}>Do something</button>
      </>
    );
  };

/** A plug-in of the tests' own, installed beside the others. */
export default definePlugin({
  id: "oracle-probe",
  screens: [
    { path: SCREENS[0], title: "A probe", tab: null, View: probe(SCREENS[0], SCREENS[1]) },
    { path: SCREENS[1], title: "Another", tab: null, View: probe(SCREENS[1], SCREENS[0]) },
  ],
});
