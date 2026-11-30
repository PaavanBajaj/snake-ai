# Pygame layout reference

Paavan selected [**Option C, history-first dashboard**](#option-c) for keyboard play and the watched-episode viewer. Its watched view gives the chart the largest region. Keyboard play puts the controls on the left and the large board on the right.

[Compare the three version 2 visual treatments for Option C.](v2/README.md)

Compare the three layouts on a **960 × 640** canvas. Each uses the same mock data. A thumbnail jumps to its layout. Expand the nine frames for an option to inspect each state. Use your browser’s **Open Image in New Tab** command for a native-size view.

| Layout | Keyboard play | Watched episode |
| --- | --- | --- |
| [**A**<br>Board with a right rail](#option-a) | [![Option A, active keyboard play](frames/a-active.svg)](#option-a) | [![Option A, watched episode with history](frames/a-watched.svg)](#option-a) |
| [**B**<br>Stacked board and chart](#option-b) | [![Option B, active keyboard play](frames/b-active.svg)](#option-b) | [![Option B, watched episode with history](frames/b-watched.svg)](#option-b) |
| [**C**<br>History-first dashboard](#option-c) | [![Option C, active keyboard play](frames/c-active.svg)](#option-c) | [![Option C, watched episode with history](frames/c-watched.svg)](#option-c) |

### Reading the frames

The live example shows six occupied cells, 3 apples, and 24 moves. From the right-facing head at (9, 5), trace left to the neck at (8, 5). The apple is at (3, 2). The next straight move hits the right wall. In the watched view, episode 50 is in progress and the chart ends at episode 49.

| Mark | Meaning |
| --- | --- |
| Solid pointed tile | Head. The point faces the direction of travel. |
| Inset square | One body segment. The gap separates neighboring cells. |
| Hollow diamond | Apple on an empty cell. |
| Bracket on the perimeter | The snake struck this edge. Its head stays in the last valid cell. |
| Cross with a black outline | The attempted cell contains a body segment. |
| Thin solid line / thick dashed line | Apples in each completed episode / trailing mean over 20 completed episodes. The mean starts at episode 20. |

## Option A

**Board with a right rail.** The board has the left 540 px. The 324 px right rail holds the mode title, counters, and controls or chart.

| Region | Placement in pixels |
| --- | --- |
| Board region | (32, 32), 540 × 576. Default grid origin (32, 50), cell 54. |
| Rail | x = 604, after a 32 px gap. Title baseline y = 76. Divider at y = 195. |
| Counters | Top y = 111. Keyboard columns at x = 604, 758. Watched columns at x = 604, 714, 824. |
| Keyboard status and hint | Left-aligned at x = 604. Status baseline y = 241, hints start at y = 274. |
| Watched chart | (604, 220), 324 × 312. Key below the chart title. |

<details>
<summary>View all nine frames for option A</summary>

**Active keyboard play.** Move 24. The head faces the right edge.

![A · Active keyboard play. Move 24. The head faces the right edge.](frames/a-active.svg)

**Wall hit.** Move 25. Compare with the preceding frame. The bracket marks the right edge beside the head.

![A · Wall hit. Move 25. Compare with the preceding frame. The bracket marks the right edge beside the head.](frames/a-wall.svg)

**Watched episode.** Episode 50 uses the same live board. All 49 completed episodes contribute to the chart.

![A · Watched episode. Episode 50 uses the same live board. All 49 completed episodes contribute to the chart.](frames/a-watched.svg)

**Keyboard start.** Three cells face right. The board waits for a valid arrow or WASD direction.

![A · Keyboard start. Three cells face right. The board waits for a valid arrow or WASD direction.](frames/a-start.svg)

**Paused.** Move 24 stays on screen with the resume hint.

![A · Paused. Move 24 stays on screen with the resume hint.](frames/a-paused.svg)

**Body hit.** In this separate game the head is at (6, 5). The cross marks the occupied cell to its left at (5, 5).

![A · Body hit. In this separate game the head is at (6, 5). The cross marks the occupied cell to its left at (5, 5).](frames/a-body.svg)

**4 × 2 board.** Four columns and two rows stay centered. The head points left.

![A · 4 × 2 board. Four columns and two rows stay centered. The head points left.](frames/a-narrow.svg)

**Full-board win.** All 15 cells on this 5 × 3 board are occupied. The apple count reaches 12 and the food marker disappears.

![A · Full-board win. All 15 cells on this 5 × 3 board are occupied. The apple count reaches 12 and the food marker disappears.](frames/a-win.svg)

**Empty history.** Episode 1 at reset. The chart reserves its axes and key before any scores exist.

![A · Empty history. Episode 1 at reset. The chart reserves its axes and key before any scores exist.](frames/a-empty.svg)

</details>

## Option B

**Stacked board and chart.** The counters share one row above the centered board. Keyboard play gives the board 460 px of height. Watching uses the lower band for history.

| Region | Placement in pixels |
| --- | --- |
| Header | Title at (32, 64). Keyboard status baseline y = 91. Divider y = 103. |
| Counters | Top y = 32, columns 138 px apart. First column x = 672 in keyboard mode and 532 in watched mode. |
| Keyboard board and hint | Board region (32, 115), 896 × 460. Default grid origin (250, 115), cell 46. One centered hint at (480, 605). |
| Watched board | Region (32, 114), 896 × 280. Default grid origin (340, 114), cell 28. |
| Watched chart | Divider y = 405. Chart at (32, 419), 896 × 189. Key in the title row. |

<details>
<summary>View all nine frames for option B</summary>

**Active keyboard play.** Move 24. The head faces the right edge.

![B · Active keyboard play. Move 24. The head faces the right edge.](frames/b-active.svg)

**Wall hit.** Move 25. Compare with the preceding frame. The bracket marks the right edge beside the head.

![B · Wall hit. Move 25. Compare with the preceding frame. The bracket marks the right edge beside the head.](frames/b-wall.svg)

**Watched episode.** Episode 50 uses the same live board. All 49 completed episodes contribute to the chart.

![B · Watched episode. Episode 50 uses the same live board. All 49 completed episodes contribute to the chart.](frames/b-watched.svg)

**Keyboard start.** Three cells face right. The board waits for a valid arrow or WASD direction.

![B · Keyboard start. Three cells face right. The board waits for a valid arrow or WASD direction.](frames/b-start.svg)

**Paused.** Move 24 stays on screen with the resume hint.

![B · Paused. Move 24 stays on screen with the resume hint.](frames/b-paused.svg)

**Body hit.** In this separate game the head is at (6, 5). The cross marks the occupied cell to its left at (5, 5).

![B · Body hit. In this separate game the head is at (6, 5). The cross marks the occupied cell to its left at (5, 5).](frames/b-body.svg)

**4 × 2 board.** Four columns and two rows stay centered. The head points left.

![B · 4 × 2 board. Four columns and two rows stay centered. The head points left.](frames/b-narrow.svg)

**Full-board win.** All 15 cells on this 5 × 3 board are occupied. The apple count reaches 12 and the food marker disappears.

![B · Full-board win. All 15 cells on this 5 × 3 board are occupied. The apple count reaches 12 and the food marker disappears.](frames/b-win.svg)

**Empty history.** Episode 1 at reset. The chart reserves its axes and key before any scores exist.

![B · Empty history. Episode 1 at reset. The chart reserves its axes and key before any scores exist.](frames/b-empty.svg)

</details>

## Option C

**History-first dashboard.** The chart takes 580 px of the watched view. The smaller board and live counters share the right column. In keyboard mode a narrow left rail leaves the main area for play.

| Region | Placement in pixels |
| --- | --- |
| Keyboard rail | x = 32 to 248. Title baseline y = 76. Counters at x = 32, 150 and top y = 111. Divider y = 195. |
| Keyboard status and hint | Left-aligned at x = 32. Status baseline y = 241, hints start at y = 274. |
| Keyboard board | Region (280, 32), 648 × 576, after a 32 px gap. Default grid origin (319, 35), cell 57. |
| Watched chart | (32, 56), 580 × 506. Key in the title row. Vertical divider x = 632. |
| Watched column | x = 656 to 928. Title baseline y = 76. Board region (656, 103), 272 × 286. Default grid origin (657, 111), cell 27. |
| Watched counters | Below the board at top y = 414. Columns at x = 656, 750, 844. |

<details open>
<summary>View all nine frames for option C</summary>

**Active keyboard play.** Move 24. The head faces the right edge.

![C · Active keyboard play. Move 24. The head faces the right edge.](frames/c-active.svg)

**Wall hit.** Move 25. Compare with the preceding frame. The bracket marks the right edge beside the head.

![C · Wall hit. Move 25. Compare with the preceding frame. The bracket marks the right edge beside the head.](frames/c-wall.svg)

**Watched episode.** Episode 50 uses the same live board. All 49 completed episodes contribute to the chart.

![C · Watched episode. Episode 50 uses the same live board. All 49 completed episodes contribute to the chart.](frames/c-watched.svg)

**Keyboard start.** Three cells face right. The board waits for a valid arrow or WASD direction.

![C · Keyboard start. Three cells face right. The board waits for a valid arrow or WASD direction.](frames/c-start.svg)

**Paused.** Move 24 stays on screen with the resume hint.

![C · Paused. Move 24 stays on screen with the resume hint.](frames/c-paused.svg)

**Body hit.** In this separate game the head is at (6, 5). The cross marks the occupied cell to its left at (5, 5).

![C · Body hit. In this separate game the head is at (6, 5). The cross marks the occupied cell to its left at (5, 5).](frames/c-body.svg)

**4 × 2 board.** Four columns and two rows stay centered. The head points left.

![C · 4 × 2 board. Four columns and two rows stay centered. The head points left.](frames/c-narrow.svg)

**Full-board win.** All 15 cells on this 5 × 3 board are occupied. The apple count reaches 12 and the food marker disappears.

![C · Full-board win. All 15 cells on this 5 × 3 board are occupied. The apple count reaches 12 and the food marker disappears.](frames/c-win.svg)

**Empty history.** Episode 1 at reset. The chart reserves its axes and key before any scores exist.

![C · Empty history. Episode 1 at reset. The chart reserves its axes and key before any scores exist.](frames/c-empty.svg)

</details>

## Shared drawing measurements

- Use a 32 px outer margin. Region positions above are measured from the top left. Text coordinates are baselines. Counter labels sit 13 px below the counter top and numbers sit 57 px below it.
- Set the mode title in 26 px Arial or Helvetica. Chart titles and rail statuses use 22 px. Controls, inline status and empty history use 16 px. The chart key and axis titles use 14 px. Counter labels and ticks use 13 px. Use 40 px Menlo or a fixed-width fallback for values. Anchor the first digit at the column’s x coordinate as the value grows. Stacked hint lines are 24 px apart.
- Center the whole board in its region. For a region of width W and height H, use the integer part of `min(W / max(columns, 10), H / max(rows, 10))` for the cell side. Centering rounds down to a whole pixel. A small board keeps the layout’s default symbol size.
- The body occupies 72% of each cell, with a 14% inset. The head uses the same vertical inset and points to 89% of the cell width, rotated to the heading. The apple diamond spans 54% of a cell with a 7.5% stroke. The wall bracket spans 70% of the struck edge. The body cross spans 44% of the struck cell, over a black under-stroke.
- Use black `#000000` for the canvas, white `#FFFFFF` for the primary text and head, and `#B7C0BF` for secondary text. Grid lines are `#293231`, perimeter and dividers `#64706E`, body `#C9D3D0`, apple `#BEF477` and impact `#FF936D`.
- Draw completed apple scores in `#A4AEAD` with a 1.6 px solid stroke. Draw the 20-episode mean in `#BEF477` with a 2.6 px stroke, 7 px on and 4 px off. The horizontal axis is completed episode number and the vertical axis is apples. The first mean in this mock is 2.4 at episode 20.

The [sample states](fixtures.ts) supply the [layout renderer](render.ts). To regenerate the checked-in SVGs, run `deno run --no-config --allow-write=./frames render.ts` from this directory.
