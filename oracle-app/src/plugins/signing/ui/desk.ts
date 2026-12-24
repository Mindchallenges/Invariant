"use client";

import { useState, useSyncExternalStore } from "react";
import { createKept, useBusy, useHost, usePasskey, useRunning, useSender } from "../../../sdk";
import type { Signers } from "../entities/contract";
import { isTouched } from "../entities/draft";
import { type Deciding, type DecidingState, createDeciding } from "../use-cases/deciding";
import { type MakingAPasskey, type MakingState, createMaking } from "../use-cases/making";
import type { Newest, Read } from "../use-cases/newest";
import { type Removing, createRemoving } from "../use-cases/removing";
import { type KeyRing, type KeyRingState, createKeyRing, createSignersRead } from "../use-cases/signers";

/** The feature put together: every port gets its adapter here. */

/** The state of whatever is watched, drawn again with every change. */
const useWatched = <S>(one: { state(): S; watch(changed: () => void): () => void }): S =>
  useSyncExternalStore(one.watch, one.state, one.state);

const useChecking = () => {
  const { busy } = useHost();
  return { busy, sender: useSender(), passkey: usePasskey() };
};

export function useDeciding(id: string): { readonly deciding: Deciding; readonly state: DecidingState } {
  const { reader, clock } = useHost();
  const checking = useChecking();
  const [deciding] = useState(() => createDeciding({ id, reader, clock, ...checking, kept: createKept(`oracle.signoff.${id}`) }));
  useRunning(deciding);
  const state = useWatched(deciding);
  useBusy(state.doing !== null || (state.request?.state === "open" && isTouched(state.draft)));
  return { deciding, state };
}

export interface SignersDesk {
  readonly signers: Newest<Signers>;
  readonly read: Read<Signers>;
  readonly ring: KeyRing;
  readonly said: KeyRingState;
}

export function useSigners(): SignersDesk {
  const { reader, clock } = useHost();
  const checking = useChecking();
  const [desk] = useState(() => {
    const signers = createSignersRead(reader, clock);
    return { signers, ring: createKeyRing({ signers, ...checking }) };
  });
  useRunning(desk.signers);
  const said = useWatched(desk.ring);
  useBusy(said.doing !== null);
  return { ...desk, read: useWatched(desk.signers), said };
}

export function useMaking(signers: Newest<Signers>): { readonly making: MakingAPasskey; readonly state: MakingState } {
  const { clock } = useHost();
  const checking = useChecking();
  const [making] = useState(() => createMaking({ signers, clock, ...checking, kept: createKept("oracle.passkey") }));
  useRunning(making);
  return { making, state: useWatched(making) };
}

export function useRemoving(signers: Newest<Signers>, signer: string) {
  const { reader, clock } = useHost();
  const checking = useChecking();
  const [removing] = useState<Removing>(() => createRemoving({ signer, signers, reader, clock, ...checking }));
  useRunning(removing);
  return { removing, state: useWatched(removing) };
}
