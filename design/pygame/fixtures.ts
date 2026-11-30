// Static design fixtures only. Coordinates are zero-based from the top left, head first.
export type Cell = readonly [number, number];
export type State = {
  size: Cell;
  snake: readonly [Cell, Cell, Cell, ...Cell[]];
  food: Cell | null;
  moves: number;
  status: string;
  hint: readonly string[];
  impact?: Cell;
  episode?: number;
};

const start: State = {
  size: [10, 10],
  snake: [[5, 5], [4, 5], [3, 5]],
  food: [3, 2], moves: 0, status: "Ready", hint: ["Arrows / WASD to start"],
};
const active: State = {
  ...start,
  snake: [[9, 5], [8, 5], [7, 5], [7, 6], [6, 6], [5, 6]],
  moves: 24, status: "Playing", hint: ["Arrows / WASD steer", "Space pauses"],
};
const terminalHint = ["R restarts", "Esc quits"];
export const frames: Record<string, State> = {
  start, active,
  // The fatal attempt counts. Both the pause and wall hit retain the live geometry.
  wall: { ...active, moves: 25, impact: [10, 5], status: "Wall hit", hint: terminalHint },
  paused: { ...active, status: "Paused", hint: ["Space to resume"] },
  body: {
    ...active, snake: [[6, 5], [6, 6], [5, 6], [5, 5], [5, 4], [4, 4]],
    moves: 28, impact: [5, 5], status: "Body hit", hint: terminalHint,
  },
  narrow: {
    ...active, size: [4, 2], snake: [[1, 0], [2, 0], [3, 0], [3, 1]],
    food: [0, 1], moves: 4,
  },
  win: {
    ...active, size: [5, 3],
    snake: [[4, 0], [3, 0], [2, 0], [1, 0], [0, 0], [0, 1], [1, 1], [2, 1],
            [3, 1], [4, 1], [4, 2], [3, 2], [2, 2], [1, 2], [0, 2]],
    food: null, moves: 37, status: "Board cleared", hint: terminalHint,
  },
  watched: { ...active, episode: 50 },
  empty: { ...start, episode: 1 },
};

// One apple count per completed episode, including headless games. Episode 50 is live.
export const scores = [
  0, 2, 1, 3, 0, 2, 4, 1, 3, 2, 0, 5, 3, 1, 4, 2, 5, 3, 1, 6,
  2, 4, 3, 7, 4, 2, 5, 8, 3, 6, 5, 4, 9, 5, 3, 7, 4, 8, 6, 5,
  10, 4, 7, 6, 9, 5, 12, 7, 8,
];

// The first mean belongs to episode 20, after a full window of completed games.
export function trailingMeans(completed: readonly number[]): number[] {
  return completed.slice(19).map((_, i) => {
    const window = completed.slice(i, i + 20);
    return window.reduce((sum, score) => sum + score, 0) / 20;
  });
}
