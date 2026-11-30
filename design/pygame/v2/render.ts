import { type Cell, frames, scores, type State, trailingMeans } from "../fixtures.ts";

// Three paints for the same Option C fixtures, on a 960 × 640 black stage.
// Titles, large tabular values and small labels follow an 8 px placement rhythm.
// Each composition keeps the board and its readouts on one side of the chart.
type Style = "ledger" | "plotter" | "scoreboard";
type Anchor = "start" | "middle" | "end";
type TextRole = "title" | "label" | "value" | "control" | "status" | "axis";

const colors = {
  ledger:    { ink: "#B8B9AE", grid: "#282B27", edge: "#64685E", body: "#CECEC1", score: "#B7BAAB", accent: "#C9EF88" },
  plotter:   { ink: "#A9B9B1", grid: "#39453F", edge: "#61776B", body: "#B1CEC0", score: "#A2BAAF", accent: "#82F2B7" },
  scoreboard: { ink: "#BBC0B6", grid: "#2B3029", edge: "#66705E", body: "#DDE4D2", score: "#AAB49E", accent: "#C6FC58" },
};
const white = "#FFFFFF", hit = "#FF936D";
const sans = "Helvetica Neue, Arial, sans-serif";
const mono = "Menlo, Consolas, DejaVu Sans Mono, monospace";
const serif = "Georgia, Liberation Serif, serif";
const condensed = "DIN Condensed, Impact, Liberation Sans Narrow, sans-serif";

function typography(style: Style) {
  const title = { ledger: serif, plotter: mono, scoreboard: condensed }[style];
  return `<style>
    text{fill:${white};font-family:${sans}}
    .title,.status{font-family:${title};font-weight:${style === "scoreboard" ? 700 : 400}}
    .label,.axis{font-family:${style === "ledger" ? sans : mono};fill:${colors[style].ink}}
    .label{letter-spacing:1.2px;font-weight:600}
    .value{font-family:${style === "scoreboard" ? condensed : mono};font-weight:${style === "scoreboard" ? 700 : 400};font-variant-numeric:tabular-nums lining-nums}
    .control{font-family:${style === "plotter" ? mono : sans};fill:${colors[style].ink}}
  </style>`;
}

function text(x: number, y: number, words: string | number, role: TextRole, size: number, anchor: Anchor = "start", width?: number) {
  const fit = width === undefined ? "" : ` textLength="${width}" lengthAdjust="spacingAndGlyphs"`;
  return `<text x="${x}" y="${y}" class="${role}" font-size="${size}" text-anchor="${anchor}"${fit}>${words}</text>`;
}
function path(d: string, color: string, weight: number, extra = "") {
  return `<path d="${d}" fill="none" stroke="${color}" stroke-width="${weight}" ${extra}/>`;
}
function rule(x: number, y: number, width: number, color: string) {
  return path(`M${x} ${y + .5}h${width}`, color, 1);
}
const rounded = (value: number) => Number(value.toFixed(2));

function grid(style: Style, cols: number, rows: number, cell: number) {
  const { grid, edge } = colors[style], width = cols * cell, height = rows * cell;
  const lines: string[] = [];
  if (style === "plotter") {
    // Crosses locate cell boundaries and the perimeter ticks carry them to the edges.
    for (let col = 1; col < cols; col++) {
      const x = col * cell + .5;
      lines.push(`M${x} 0v4 M${x} ${height}v-4`);
      for (let row = 1; row < rows; row++) {
        const y = row * cell + .5;
        lines.push(`M${x - 2} ${y}h4 M${x} ${y - 2}v4`);
      }
    }
    for (let row = 1; row < rows; row++) {
      lines.push(`M0 ${row * cell + .5}h4 M${width} ${row * cell + .5}h-4`);
    }
  } else {
    for (let col = 1; col < cols; col++) lines.push(`M${col * cell + .5} 0v${height}`);
    for (let row = 1; row < rows; row++) lines.push(`M0 ${row * cell + .5}h${width}`);
  }
  return path(lines.join(" "), grid, 1, style === "scoreboard" ? 'stroke-dasharray="2 4"' : "") +
    `<rect x=".5" y=".5" width="${width - 1}" height="${height - 1}" fill="none" stroke="${edge}"/>`;
}

function board(style: Style, state: State, x: number, y: number, side: number) {
  const [cols, rows] = state.size;
  const cell = Math.floor(side / Math.max(10, cols, rows));
  const left = x + Math.floor((side - cols * cell) / 2);
  const top = y + Math.floor((side - rows * cell) / 2);
  const c = colors[style];
  const tile = ([col, row]: Cell, shape: string) =>
    `<g transform="translate(${col * cell} ${row * cell}) scale(${cell})">${shape}</g>`;
  const marks = [grid(style, cols, rows, cell)];
  const [head, neck] = state.snake;
  // Only connect consecutive segments. This makes a folded or full snake traceable.
  if (style !== "ledger") {
    const centers = state.snake.map(([col, row]) => `${(col + .5) * cell},${(row + .5) * cell}`);
    marks.push(path(`M${centers.join(" L")}`, c.body, cell * (style === "scoreboard" ? .49 : .24)));
  }
  for (const pos of state.snake.slice(1)) {
    marks.push(tile(pos, `<rect x=".13" y=".13" width=".74" height=".74" fill="${c.body}"/>`));
  }
  const angle = Math.atan2(head[1] - neck[1], head[0] - neck[0]) * 180 / Math.PI;
  const eyes = style === "scoreboard" ? '<path d="M.46 .25h.1v.1h-.1z M.46 .65h.1v.1h-.1z"/>' : "";
  marks.push(tile(head, `<g transform="rotate(${angle} .5 .5)"><path d="M.12 .13H.56L.89 .5 .56 .87H.12Z" fill="${white}"/>${eyes}</g>`));
  if (state.food) marks.push(tile(state.food, path("M.5 .22 .78 .5 .5 .78 .22 .5Z", c.accent, .076)));
  if (state.impact) {
    const [col, row] = state.impact;
    if (col === cols) {
      marks.push(tile([cols - 1, row], path("M.9 .13H1V.87H.9", hit, .08)));
    } else {
      const cross = "M.27 .27 .73 .73 M.73 .27 .27 .73";
      marks.push(tile(state.impact, path(cross, "#000", .19) + path(cross, hit, .08)));
    }
  }
  return `<g aria-label="Board" transform="translate(${left} ${top})">\n${marks.join("\n")}\n</g>`;
}

// Positions are baselines, except for plot bounds. Both series and their keys use the same strokes.
const plots = {
  ledger:     { top: 165, bottom: 478, left: 69, right: 596, key: 573, keyX: 40, axis: 536 },
  plotter:    { top: 167, bottom: 530, left: 72, right: 596, key: 110, keyX: 40, axis: 595 },
  scoreboard: { top: 189, bottom: 483, left: 72, right: 596, key: 139, keyX: 40, axis: 554 },
};

function chart(style: Style, completed: readonly number[]) {
  const c = colors[style], p = plots[style];
  const last = Math.max(20, completed.length);
  const px = (episode: number) => rounded(p.left + (episode - 1) / (last - 1) * (p.right - p.left));
  const py = (score: number) => rounded(p.bottom - score / 12 * (p.bottom - p.top));
  const dash = 'stroke-dasharray="7 5"';
  const parts = [text(40, p.top - 22, "Apples", "axis", 15),
    text(600, p.axis, "Completed episode", "axis", 15, "end")];
  const keyX = p.keyX, keyY = p.key;
  parts.push(path(`M${keyX} ${keyY}h28`, c.score, 1.8), text(keyX + 36, keyY + 5, "Score", "axis", 14));
  parts.push(path(`M${keyX + 112} ${keyY}h30`, c.accent, 3, dash), text(keyX + 150, keyY + 5, "20-ep mean", "axis", 14));
  const raw = completed.map((score, i) => `${px(i + 1)},${py(score)}`);
  if (style === "scoreboard" && raw.length) {
    parts.push(`<path d="M${p.left} ${p.bottom} L${raw.join(" ")} L${p.right} ${p.bottom}Z" fill="#10150D"/>`);
  }
  for (const value of [0, 4, 8, 12]) {
    const y = py(value);
    parts.push(path(`M${p.left} ${y}H${p.right}`, value === 0 ? c.edge : c.grid, 1,
      style === "plotter" && value !== 0 ? 'stroke-dasharray="2 5"' : ""));
    parts.push(text(p.left - 12, rounded(y + 4), value, "axis", 14, "end"));
  }
  for (const ep of (completed.length ? [1, 10, 20, 30, 40, 49] : [1, 10, 20])) {
    parts.push(path(`M${px(ep)} ${p.bottom}v5`, c.edge, 1), text(px(ep), p.bottom + 25, ep, "axis", 14, "middle"));
  }
  if (!completed.length) {
    parts.push(text((p.left + p.right) / 2, (p.top + p.bottom) / 2 + 5, "No completed episodes", "control", 16, "middle"));
  } else {
    const mean = trailingMeans(completed).map((score, i) => `${px(i + 20)},${py(score)}`);
    parts.push(`<polyline points="${raw.join(" ")}" fill="none" stroke="${c.score}" stroke-width="1.8" stroke-linejoin="round"/>`);
    parts.push(`<polyline points="${mean.join(" ")}" fill="none" stroke="${c.accent}" stroke-width="3" ${dash}/>`);
    parts.push(`<circle cx="${px(completed.length)}" cy="${py(completed[completed.length - 1])}" r="3.5" fill="#000" stroke="${c.score}" stroke-width="1.8"/>`);
  }
  return parts.join("\n");
}

type Metric = readonly [string, number];
function stackedMetric([name, value]: Metric, x: number, labelY: number, numberY: number, size: number) {
  return text(x, labelY, name, "label", 13) + text(x, numberY, value, "value", size);
}
function hints(state: State, y: number) {
  return state.hint.map((hint, i) => text(40, y + i * 26, hint, "control", 17)).join("\n");
}

function ledger(state: State, metrics: Metric[], watched: boolean) {
  const x = watched ? 660 : 40, right = watched ? 920 : 312;
  const rowY = watched ? 406 : 156, step = watched ? 59 : 89;
  const rows = metrics.map(([name, value], i) => {
    const y = rowY + step * i, baseline = y + (watched ? 39 : 59);
    return rule(x, y, right - x, colors.ledger.edge) + text(x, baseline - 3, name, "label", 13) +
      text(right, baseline, value, "value", watched ? 32 : 49, "end");
  });
  if (watched) return [
    text(40, 80, "Score history", "title", 48), rule(40, 99, 560, colors.ledger.edge), chart("ledger", state.episode === 1 ? [] : scores),
    text(x, 79, "Watched episode", "title", 31), rule(x, 99, 260, colors.ledger.edge), board("ledger", state, x, 125, 260), ...rows,
  ];
  return [
    text(x, 83, "Keyboard play", "title", 44), ...rows, rule(x, rowY + step * 2, right - x, colors.ledger.edge),
    text(x, 493, state.status, "status", 32), hints(state, 548), board("ledger", state, 360, 40, 560),
  ];
}

function plotter(state: State, metrics: Metric[], watched: boolean) {
  const edge = colors.plotter.edge;
  if (watched) return [
    text(40, 70, "Score history", "title", 32), text(660, 70, "Watched episode", "title", 25),
    rule(40, 82, 560, edge), rule(660, 82, 260, edge), chart("plotter", state.episode === 1 ? [] : scores),
    ...metrics.map((m, i) => stackedMetric(m, 660 + 91 * i, 173, 231, 45)),
    board("plotter", state, 660, 270, 260),
  ];
  return [
    text(40, 70, "Keyboard play", "title", 29), rule(40, 82, 272, edge), text(40, 122, state.status, "status", 20),
    ...metrics.map((m, i) => stackedMetric(m, 40 + 141 * i, 275, 345, 58)),
    rule(40, 512, 272, edge), hints(state, 550), board("plotter", state, 360, 40, 560),
  ];
}

function scoreboard(state: State, metrics: Metric[], watched: boolean) {
  const edge = colors.scoreboard.edge;
  if (watched) return [
    text(40, 83, "Score history", "title", 64, "start", 285), text(660, 79, "Watched episode", "title", 41, "start", 241),
    rule(40, 101, 880, edge), chart("scoreboard", state.episode === 1 ? [] : scores),
    text(660, 179, metrics[0][0], "label", 13), text(920, 189, metrics[0][1], "value", 80, "end"),
    board("scoreboard", state, 660, 223, 260),
    ...metrics.slice(1).map((m, i) => stackedMetric(m, 660 + 138 * i, 525, 592, 70)),
  ];
  return [
    text(40, 86, "Keyboard play", "title", 62, "start", 269), text(40, 137, state.status, "status", 32),
    rule(40, 165, 272, edge),
    ...metrics.map((m, i) => stackedMetric(m, 40, 216 + i * 139, 298 + i * 139, 88)),
    rule(40, 512, 272, edge), hints(state, 550), board("scoreboard", state, 360, 40, 560),
  ];
}

const compositions = { ledger, plotter, scoreboard };
const output = new URL("./frames/", import.meta.url);
Deno.mkdirSync(output, { recursive: true });
for (const style of ["ledger", "plotter", "scoreboard"] as const) {
  for (const [frame, state] of Object.entries(frames)) {
    const metrics: Metric[] = [["APPLES", state.snake.length - 3], ["MOVES", state.moves]];
    if (state.episode !== undefined) metrics.unshift(["EPISODE", state.episode]);
    const title = `${style}, ${state.episode === undefined ? "keyboard, " + state.status : "watched episode " + state.episode}`;
    const elements = compositions[style](state, metrics, state.episode !== undefined);
    const svg = [
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 640" width="960" height="640" role="img" aria-labelledby="title">',
      `<title id="title">${title}</title>`, typography(style), '<rect width="960" height="640" fill="#000"/>',
      ...elements, "</svg>", "",
    ].join("\n");
    Deno.writeTextFileSync(new URL(`${style}-${frame}.svg`, output), svg);
  }
}
