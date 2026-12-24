/**
 * A few places for many: only so many drawings have a frame at once.
 *
 * Whoever is near the screen wants a place. One that went away keeps its own
 * until another needs it, so scrolling back a little draws nothing again.
 */
export interface Places {
  /** `given` is told whenever the place is there or is taken away. */
  enter(given: (has: boolean) => void): Place;
}

export interface Place {
  want(near: boolean): void;
  leave(): void;
}

interface Guest {
  readonly given: (has: boolean) => void;
  wants: boolean;
}

export function createPlaces(most: number): Places {
  /** Both in the order they came. */
  const seated = new Set<Guest>();
  const waiting = new Set<Guest>();

  function settle(): void {
    for (const guest of [...waiting]) {
      const idle = seated.size < most ? null : [...seated].find((one) => !one.wants);
      if (idle === undefined) return;
      if (idle !== null) {
        seated.delete(idle);
        idle.given(false);
      }
      waiting.delete(guest);
      seated.add(guest);
      guest.given(true);
    }
  }

  return {
    enter(given) {
      const guest: Guest = { given, wants: false };
      return {
        want(near) {
          guest.wants = near;
          if (near && !seated.has(guest)) waiting.add(guest);
          if (!near) waiting.delete(guest);
          settle();
        },
        leave() {
          waiting.delete(guest);
          seated.delete(guest);
          settle();
        },
      };
    },
  };
}
