// Static design fixtures only. Coordinates are zero-based from the top left, head first.
type Cell = readonly [number, number];
type Box = readonly [x: number, y: number, width: number, height: number];
type State = {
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
const frames: Record<string, State> = {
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
const scores = [
  0, 2, 1, 3, 0, 2, 4, 1, 3, 2, 0, 5, 3, 1, 4, 2, 5, 3, 1, 6,
  2, 4, 3, 7, 4, 2, 5, 8, 3, 6, 5, 4, 9, 5, 3, 7, 4, 8, 6, 5,
  10, 4, 7, 6, 9, 5, 12, 7, 8,
];
type Option = "a" | "b" | "c";
const names: Record<Option, string> = {
  a: "Board with a right rail", b: "Stacked board and chart", c: "History-first dashboard",
};

const ink = {
  black: "#000000", white: "#FFFFFF", secondary: "#B7C0BF", grid: "#293231",
  edge: "#64706E", body: "#C9D3D0", raw: "#A4AEAD", lime: "#BEF477", hit: "#FF936D",
};
const roundCoord = (value: number) => Number(value.toFixed(2));

function line(x1: number, y1: number, x2: number, y2: number, color: string, width = 1) {
  return `<line x1="${roundCoord(x1)}" y1="${roundCoord(y1)}" x2="${roundCoord(x2)}" y2="${roundCoord(y2)}" stroke="${color}" stroke-width="${width}"/>`;
}

function label(x: number, y: number, value: string | number, size = 16, color = ink.white,
               anchor: "start" | "middle" | "end" = "start", font = "Arial, Helvetica, sans-serif") {
  return `<text x="${x}" y="${y}" text-anchor="${anchor}" fill="${color}" font-family="${font}" font-size="${size}">${value}</text>`;
}

function metric(x: number, top: number, name: string, value: number) {
  return label(x, top + 13, name.toUpperCase(), 13, ink.secondary) +
    label(x, top + 57, value, 40, ink.white, "start", "Menlo, Consolas, monospace");
}

function board([x, y, w, h]: Box, state: State) {
  const [cols, rows] = state.size;
  // Cap at the layout’s 10 × 10 cell size so a small board keeps the same symbol scale.
  const cell = Math.floor(Math.min(w / Math.max(10, cols), h / Math.max(10, rows)));
  const width = cols * cell, height = rows * cell;
  const marks = [];
  for (let col = 1; col < cols; col++) marks.push(line(col * cell, 0, col * cell, height, ink.grid));
  for (let row = 1; row < rows; row++) marks.push(line(0, row * cell, width, row * cell, ink.grid));
  marks.push(`<rect width="${width}" height="${height}" fill="none" stroke="${ink.edge}"/>`);

  // Define marks in units of one cell. Translation places each mark on its board cell.
  const place = ([cx, cy]: Cell, mark: string) =>
    `<g transform="translate(${cx * cell} ${cy * cell}) scale(${cell})">${mark}</g>`;
  const [head, neck, ...tail] = state.snake;
  for (const pos of [neck, ...tail]) {
    marks.push(place(pos, `<rect x=".14" y=".14" width=".72" height=".72" fill="${ink.body}"/>`));
  }
  const angle = Math.atan2(head[1] - neck[1], head[0] - neck[0]) * 180 / Math.PI;
  marks.push(place(head, `<path transform="rotate(${angle} .5 .5)" d="M.13 .14 H.53 L.89 .5 .53 .86 H.13 Z" fill="${ink.white}"/>`));
  if (state.food) {
    marks.push(place(state.food, `<path d="M.5 .23 .77 .5 .5 .77 .23 .5 Z" fill="none" stroke="${ink.lime}" stroke-width=".075"/>`));
  }
  if (state.impact) {
    const [cx, cy] = state.impact;
    // The wall fixture strikes the right border. The body fixture crosses the occupied tile.
    if (cx === cols) {
      marks.push(place([cx - 1, cy], `<path d="M.91 .15 H1 V.85 H.91" fill="none" stroke="${ink.hit}" stroke-width=".08"/>`));
    } else {
      const cross = "M.28 .28 .72 .72 M.72 .28 .28 .72";
      marks.push(place(state.impact, `<path d="${cross}" fill="none" stroke="${ink.black}" stroke-width=".18"/><path d="${cross}" fill="none" stroke="${ink.hit}" stroke-width=".07"/>`));
    }
  }
  return `<g transform="translate(${x + Math.floor((w - width) / 2)} ${y + Math.floor((h - height) / 2)})">\n${marks.join("\n")}\n</g>`;
}

function chart([x, y, w, h]: Box, completed: readonly number[]) {
  const compact = w < 500;
  const keyX = compact ? x : x + w - 212, keyY = y + (compact ? 48 : 16);
  const left = x + 26, right = x + w - 10;
  const top = y + (compact ? 93 : 64), bottom = y + h - 49;
  const lastEpisode = Math.max(20, completed.length);
  const px = (ep: number) => roundCoord(left + (ep - 1) / (lastEpisode - 1) * (right - left));
  const py = (score: number) => roundCoord(bottom - score / 12 * (bottom - top));
  const dash = 'stroke-dasharray="7 4"';
  const parts = [
    label(x, y + 22, "Score history", 22),
    line(keyX, keyY, keyX + 22, keyY, ink.raw, 1.6),
    label(keyX + 30, keyY + 5, "Score", 14, ink.secondary),
    `<path d="M${keyX + 83} ${keyY}h24" stroke="${ink.lime}" stroke-width="2.6" ${dash}/>`,
    label(keyX + 115, keyY + 5, "20-ep mean", 14, ink.secondary),
    label(x, top - 13, "Apples", 14, ink.secondary),
    label(right, y + h - 3, "Completed episode", 14, ink.secondary, "end"),
  ];
  for (const tick of [0, 4, 8, 12]) {
    parts.push(line(left, py(tick), right, py(tick), ink.grid));
    parts.push(label(left - 7, roundCoord(py(tick) + 4), tick, 13, ink.secondary, "end"));
  }
  parts.push(line(left, top, left, bottom, ink.edge), line(left, bottom, right, bottom, ink.edge));
  for (const tick of (completed.length ? [1, 10, 20, 30, 40, 49] : [1, 10, 20])) {
    parts.push(line(px(tick), bottom, px(tick), bottom + 4, ink.edge));
    parts.push(label(px(tick), bottom + 21, tick, 13, ink.secondary, "middle"));
  }
  if (completed.length === 0) {
    parts.push(label(roundCoord((left + right) / 2), roundCoord((top + bottom) / 2), "No completed episodes", 16, ink.secondary, "middle"));
  } else {
    const raw = completed.map((score, i) => `${px(i + 1)},${py(score)}`);
    // Index 19 ends the first full window. Never average an incomplete prefix.
    const mean = completed.slice(19).map((_, i) => {
      const sum = completed.slice(i, i + 20).reduce((a, b) => a + b, 0);
      return `${px(i + 20)},${py(sum / 20)}`;
    });
    parts.push(`<polyline points="${raw.join(" ")}" fill="none" stroke="${ink.raw}" stroke-width="1.6" stroke-linejoin="round"/>`);
    parts.push(`<polyline points="${mean.join(" ")}" fill="none" stroke="${ink.lime}" stroke-width="2.6" ${dash}/>`);
  }
  return parts.join("\n");
}

// These three compositions only place regions. All share the board, score history and fixtures.
function compose(option: Option, state: State) {
  const watched = state.episode !== undefined;
  const title = watched ? "Watched episode" : "Keyboard play";
  const counters: [string, number][] = [["Apples", state.snake.length - 3], ["Moves", state.moves]];
  if (state.episode !== undefined) counters.unshift(["Episode", state.episode]);
  const metrics = (x: number, y: number, step: number) =>
    counters.map(([name, value], i) => metric(x + i * step, y, name, value)).join("\n");
  const history = state.episode === 1 ? [] : scores;
  const status = (x: number, y: number) => label(x, y, state.status, 22);
  const hints = (x: number, y: number) =>
    state.hint.map((hint, i) => label(x, y + i * 24, hint, 16, ink.secondary)).join("\n");

  if (option === "a") {
    return [
      board([32, 32, 540, 576], state),
      label(604, 76, title, 26), metrics(604, 111, watched ? 110 : 154),
      line(604, 195, 928, 195, ink.edge),
      watched ? chart([604, 220, 324, 312], history) : status(604, 241) + hints(604, 274),
    ];
  }
  if (option === "b") {
    return [
      label(32, 64, title, 26), watched ? "" : label(32, 91, state.status, 16, ink.secondary),
      metrics(watched ? 532 : 672, 32, 138), line(32, 103, 928, 103, ink.edge),
      board(watched ? [32, 114, 896, 280] : [32, 115, 896, 460], state),
      watched ? line(32, 405, 928, 405, ink.edge) + chart([32, 419, 896, 189], history)
              : label(480, 605, state.hint.join(" · "), 16, ink.secondary, "middle"),
    ];
  }
  if (watched) {
    return [
      chart([32, 56, 580, 506], history), line(632, 32, 632, 608, ink.edge),
      label(656, 76, title, 26), board([656, 103, 272, 286], state),
      metrics(656, 414, 94),
    ];
  }
  return [
    label(32, 76, title, 26), metrics(32, 111, 118), line(32, 195, 248, 195, ink.edge),
    status(32, 241), hints(32, 274), board([280, 32, 648, 576], state),
  ];
}

const output = new URL("./frames/", import.meta.url);
Deno.mkdirSync(output, { recursive: true });
for (const option of ["a", "b", "c"] as const) {
  for (const [name, state] of Object.entries(frames)) {
    const title = `Option ${option.toUpperCase()}, ${names[option]}: ${state.episode === undefined ? "keyboard, " + state.status : "watched episode " + state.episode}`;
    const svg = [
      '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="640" viewBox="0 0 960 640" role="img" aria-labelledby="title">',
      `<title id="title">${title}</title>`, '<rect width="960" height="640" fill="#000000"/>',
      ...compose(option, state), "</svg>", "",
    ].join("\n");
    Deno.writeTextFileSync(new URL(`${option}-${name}.svg`, output), svg);
  }
}
