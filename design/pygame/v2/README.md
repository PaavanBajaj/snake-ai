# History-first dashboard, version 2

Paavan selected [**Scoreboard**](#scoreboard) as the runtime reference for the Pygame board, keyboard play and watched episodes.

Compare the watched and keyboard views at the same moment. The mock data is episode 50, 3 apples and 24 moves. A thumbnail jumps to that treatment’s nine frames. From a checkout, open the [HTML viewer](index.html) to switch treatments while holding any frame fixed.

| Treatment | Watched episode | Keyboard play |
| --- | --- | --- |
| [**Ledger**](#ledger) | [![Ledger, watched episode](frames/ledger-watched.svg)](#ledger) | [![Ledger, keyboard play](frames/ledger-active.svg)](#ledger) |
| [**Plotter**](#plotter) | [![Plotter, watched episode](frames/plotter-watched.svg)](#plotter) | [![Plotter, keyboard play](frames/plotter-active.svg)](#plotter) |
| [**Scoreboard**](#scoreboard) | [![Scoreboard, watched episode](frames/scoreboard-watched.svg)](#scoreboard) | [![Scoreboard, keyboard play](frames/scoreboard-active.svg)](#scoreboard) |

## Ledger

Serif headings and right-aligned numbers make the counters read like a score sheet. Thin rules separate the rows, and the series key sits below the plot.

Georgia titles at 48 px for score history, 31 px for watched mode and 44 px for keyboard mode. Numbers use 32 px monospace in watched mode and 49 px in keyboard mode. The watched board starts at (660, 125). Its three counter rows start below the board at y = 406, 465 and 524. The apple and mean use `#C9EF88`.

<details>
<summary>View the nine Ledger frames</summary>

**Watched episode**

![Ledger, watched episode](frames/ledger-watched.svg)

**Active keyboard play**

![Ledger, active keyboard play](frames/ledger-active.svg)

**Keyboard start**

![Ledger, keyboard start](frames/ledger-start.svg)

**Paused**

![Ledger, paused](frames/ledger-paused.svg)

**Wall hit**

![Ledger, wall hit](frames/ledger-wall.svg)

**Body hit**

![Ledger, body hit](frames/ledger-body.svg)

**4 × 2 board**

![Ledger, 4 × 2 board](frames/ledger-narrow.svg)

**Full-board win**

![Ledger, full-board win](frames/ledger-win.svg)

**Empty history**

![Ledger, empty history](frames/ledger-empty.svg)

</details>

## Plotter

The right-hand readout sits directly above the board. Small crosses mark cell boundaries, and the bottom of the grid lines up with the chart’s zero line.

Menlo or monospace titles at 32 px for score history, 25 px for watched mode and 29 px for keyboard mode. Numbers are 45 px in watched mode and 58 px in keyboard mode. The watched counters start at x = 660, 751 and 842. The board starts at (660, 270). The apple and mean use `#82F2B7`.

<details>
<summary>View the nine Plotter frames</summary>

**Watched episode**

![Plotter, watched episode](frames/plotter-watched.svg)

**Active keyboard play**

![Plotter, active keyboard play](frames/plotter-active.svg)

**Keyboard start**

![Plotter, keyboard start](frames/plotter-start.svg)

**Paused**

![Plotter, paused](frames/plotter-paused.svg)

**Wall hit**

![Plotter, wall hit](frames/plotter-wall.svg)

**Body hit**

![Plotter, body hit](frames/plotter-body.svg)

**4 × 2 board**

![Plotter, 4 × 2 board](frames/plotter-narrow.svg)

**Full-board win**

![Plotter, full-board win](frames/plotter-win.svg)

**Empty history**

![Plotter, empty history](frames/plotter-empty.svg)

</details>

## Scoreboard

Condensed numerals give the episode number its own row. A lightly filled score trace makes peaks easy to find, and the head has two cutout eyes.

Use DIN Condensed with Impact and sans-serif fallbacks. Titles are 64 px for score history, 41 px for watched mode and 62 px for keyboard mode.

- **Keyboard.** The default board begins at (360, 40) with 56 px cells. In the left rail at x = 40, the status baseline is y = 137. The 88 px apple and move values sit at y = 298 and 437. Hints begin at y = 550 and are spaced 26 px apart.
- **Watched.** The plot spans (72, 189) to (596, 483). The 80 px episode number is right-aligned at (920, 189). The 26 px-cell board starts at (660, 223). Below it, the 70 px apple and move values align at y = 592, at x = 660 and 798.
- **Board and chart marks.** Use `#000000` for the canvas, `#FFFFFF` for the head and primary text, `#DDE4D2` for the connected body, `#BBC0B6` for secondary text, `#2B3029` for the grid and `#66705E` for its border. The impact mark is `#FF936D`. Draw raw scores with a 1.8 px solid `#AAB49E` line over a `#10150D` fill. The 3 px mean uses `#C6FC58`, 7 px on and 5 px off. The hollow apple diamond uses the same green.

<details open>
<summary>View the nine Scoreboard frames</summary>

**Watched episode**

![Scoreboard, watched episode](frames/scoreboard-watched.svg)

**Active keyboard play**

![Scoreboard, active keyboard play](frames/scoreboard-active.svg)

**Keyboard start**

![Scoreboard, keyboard start](frames/scoreboard-start.svg)

**Paused**

![Scoreboard, paused](frames/scoreboard-paused.svg)

**Wall hit**

![Scoreboard, wall hit](frames/scoreboard-wall.svg)

**Body hit**

![Scoreboard, body hit](frames/scoreboard-body.svg)

**4 × 2 board**

![Scoreboard, 4 × 2 board](frames/scoreboard-narrow.svg)

**Full-board win**

![Scoreboard, full-board win](frames/scoreboard-win.svg)

**Empty history**

![Scoreboard, empty history](frames/scoreboard-empty.svg)

</details>

## Shared measurements

Use a 960 × 640 black canvas and 40 px outer margins. In keyboard mode the 560 × 560 board region starts at (360, 40). In watched mode the chart fills the left column and the 260 × 260 board region starts at x = 660. The default grid has 56 px cells in keyboard mode and 26 px cells in watched mode. Smaller boards keep that cell size and stay centered in their region.

Primary text and the pointed head use white. The diamond marks food, the bracket marks a wall hit, and the outlined cross marks a body hit. The thin solid chart line tracks scores. The thicker dashed mean begins at episode 20. The open circle marks the latest completed score.

The [published first version](https://github.com/PaavanBajaj/snake-ai/blob/dd71d91afe39fb6f997f3eaf030376583985e0e2/design/pygame/README.md#option-c) contains the original selection. Both versions use [the same fixtures](../fixtures.ts). To regenerate these frames from this directory, run `deno run --no-config --allow-write=./frames render.ts`.
