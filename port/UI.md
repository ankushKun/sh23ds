# The two screens

How the port splits the game's interface between the top screen and the touch screen, and how the
touch screen looks. Code: `touchui.c` (the bottom screen and its kit) and the `*_draw_top`
functions of each screen. Decided 2026-10-19.

## The rule: the list below, the subject above

Every list the player picks from lives only on the touch screen, where it can be tapped or walked
with the D-Pad. The top screen shows the thing itself: the world, the item, the memo, the map, the
save file, the setting being changed. Nothing is drawn on both screens.

| Screen | Top screen | Touch screen |
| --- | --- | --- |
| Play | the game | the map around James, condition, weapon, quick slots, prompts |
| Message, subtitle | the PC's message window (Messages: Top, the default) | the play page with an "A Next" prompt; a tap anywhere is A |
| Question ("Save the game?") | the question in the message window | the answers as rows that act on one tap |
| Cutscene, movie | the scene | black, START Skip |
| Pause | the dimmed world, PAUSED, where James is and the play time | Resume, Save Game, Load Game, Options, Quit, Map, Memos |
| First run | the step's name and its two drawings, the chosen one lit; then the buttons as bound | the two choices side by side, Back and Choose; then Back and Start |
| Options | the chosen setting explained: what it does, each value and what it changes, a note when another setting overrides it; the brightness picture | five tabs, the tab's rows with their values |
| Buttons page | the chosen action and its buttons, "press a button" while waiting | the actions and their buttons |
| Save and load | James' picture framed as on the PC at the right, its left edge mirrored to fill the width, slowly drifting, with the chosen file in full at the lower left (place on the touch screen's red band, play time, saves, levels) sliding in when another is chosen, and the questions | the ten files |
| Items | the dimmed world, the item's model turning, its name and count, its text after Examine | the items, marks for Combine |
| Memos | the memo paper with the chosen memo's title, then the memo itself | the memo list |
| Map | the map across the whole width | the map's name, floors and other maps, zoom; dragging scrolls a zoomed map and moves a whole one up and down |
| Puzzles and stage panels | the puzzle's pictures, as the PC draws them | the panel text, A / B and the D-Pad's arrows as touch buttons (only the arrows its keys use: four for "D-pad", two for "Left/Right" or "Up/Down", none for a memo's picture with only "A: next") |
| Title | start00 and the pulsing logo | LOAD, CONTINUE, NEW GAME, OPTIONS, MOVIES, EXIT |
| New Game levels | both levels as chosen so far, the current one lit | the current level's choices |
| Movie Menu | the chosen movie's name | the movies |
| Game over, results | as the PC draws them | black, the prompt to go on |

Messages and subtitles can still go on the touch screen (Options, Messages: Bottom), as the
Enhanced Edition's own option has it; they then replace the play page while they are up.

## Buttons mean the same thing everywhere

- A takes the chosen row, B goes back, the D-Pad moves. A question's B is No.
- Labels: "Back" for every way out (never Close or Cancel), "Yes" and "No" for questions.
- Every prompt shows the button it stands for. On the play page that is the button bound to the
  action in the active layout (`controls_keys`), so a remapped Items shows its own button.
- Action lists (title, pause, questions) act on the first tap. Browsing lists (items, memos, save
  files, options, movies) take the first tap as a choice, which the top screen then shows, and the
  second as A.

## The look

The PC's own front end, as on the website: no boxes.

- Black with film grain that flickers in place (four noise frames swapped about twelve times a
  second, held still on the Old 3DS profile) and a soft dark edge.
- The PC font. Titles in the big font, centred, between two thin rules that fade out at the ends.
  Labels in the small font, grey, in capitals.
- Rows in the PC's grey; the chosen row white over a dark red bar that fades out at both ends
  (the website's selection bar and the PC options' band). Rows that can't be used now are dim.
- Values on the right of their row, with the PC's small arrows either side when the row is chosen.
- A footer of prompts under a thin rule: a ring with the button's letter, then the action. The
  whole prompt is the touch target, at least 28 pixels high, and it lights red for a moment when
  tapped. Shoulder buttons and START are drawn as rounded tags, the D-Pad as a cross.
- Condition as the PC's item screen draws it: the heartbeat line in green, yellow or red.

## The play page

- The map around James fills the left of the screen (tap: the map screen; the ring in its corner
  zooms). Where James has no map of the place, a dim "No map" line, no box.
- Right column: Condition (the heartbeat and its word), the weapon in hand with its rounds (tap:
  next weapon), then the three healing items with their counts (tap: use one, as the item screen's
  Use does; dim when there are none).
- Footer: Check (Attack while the weapon is up; Stomp with a downed enemy in reach, on the Aim button
  until Aim is held, then on Action), Items, Light (dim without the flashlight), Pause, each with its
  bound button. The map has no prompt: tapping the map is the way to it. The zoom ring is drawn with
  the map's pictures so the map never covers it. The map's red marks are cut to its box, as its
  picture is.
- One red line over the map says what the player should fix, the most pressing first: a room that
  won't load, game data from an older packer ("Old game data: pack it again", from the pack's
  `pack.txt` format, `nodata_pack_problem`), a weapon's motions that can't be read, then music that
  can't play.
- A new game starts with the map alone (3DS-only, for a first, blind play-through). Each part shows
  the first time James needs it and stays from then on, whatever he has later (`TOUI_SEEN_*` in
  `touchui.h`, kept in the save file):

  | Part | Shows from |
  | --- | --- |
  | Weapon | his first weapon (the plank, with the first Lying Figure) |
  | Healing | his first healing item (usually a health drink) |
  | Light prompt | the flashlight |
  | Condition | his first steps on the town's streets (stage 5), before any enemy: the heartbeat warns of what is coming. In Born From a Wish, from the start |

  The parts that are not shown yet leave their place empty. A save from an earlier build takes them
  from what James has and where he is.
- While a message or a memo's text is on the top screen, the page is blank but for the footer's
  "Next" (3DS-only), and a tap anywhere is A.
- The heartbeat moves as a monitor's does (3DS-only, `touchui.c` `ekg`; the PC's item screen draws
  its line still): a bright point sweeps the beat left to right and the line fades behind it, then a
  pause until the next sweep. Faint scan lines behind it light up with the same fade, the line has a
  glow, and the box's inner edge a vignette, all in the condition's colour; the box and its word
  brighten as the point passes the tall stroke. From full health to none, the sweep goes from 1.0 s
  to 0.5 s and the pause from 0.58 s to 0.08 s. While it shows, its corner of the screen (x from 216,
  y to 76, `touchui.c` `COND_X0`) is drawn again 30 times a second (15 on the original 3DS), alone
  and cut to that corner, over the page drawn last; the whole page is drawn only on a change, or
  when the grain flickers on the New 3DS. The three glow layers share one set of mitres per point. In
  Azahar (the er05 save point, health 60, `perflog 1`), the touch screen's CPU time per frame went
  from 0.53 ms to 0.33 ms on the New 3DS (0.11 ms without the heartbeat) and from 0.44 ms to 0.22 ms
  on the original 3DS.

## The item screen

The whole game stands still while it is open (Y): James, enemies, the camera and every program wait,
and the music and the radio go on (the radio ducked by half). The PC does the same (the game loop's
inventory branch). With the radio chosen, A switches it and Left / Right set its volume; the
touch screen's buttons say On/Off, Vol - and Vol + (`radio` in `inventory_draw`).

The chosen item turns as its 3D model over the dimmed room. An item without one, and Mary's photo and
letter (they change during the game), show the PC item menu's 2D icon instead (3DS-only: the PC
draws the icons in its list). Examine on the photo or the letter puts its picture over the screen
with its text, as the PC does (the letter blank once flag 626 is set); A, B or X closes it.

## Language

Everything the PC wrote comes from the pack in the language in effect (the Language option, the
console's language by default). What the port wrote itself is English in the source and goes through
`tr()` (`i18n.c`) wherever it is shown: `touchui.c` (`text`, `label`, the footer, the header, the tabs
and the menu rows), `figures.c`, `optmenu.c` (`expand`), `savescreen.c`, `map.c`, `controls.c`, `setup.c`
and the puzzle panels of `prog_*.c`. `tr()` looks the English text up in a table (French, German,
Italian, Spanish) and returns it unchanged when there is no entry, so it is safe on any string. Rules:

- Translations are Windows-1252 bytes written as octal escapes (the font's codes, `font.h`).
- Format strings go through `tr()` before `snprintf` (`tr("File %d")`), with the same specifiers in
  the same order; `{TOKENS}` of the options' texts stay in the translation.
- A puzzle panel's last line holds its keys in English ("D-pad: floor  A: press  B: leave"): touchui
  reads them to build the footer and the D-pad caption, then shows the verbs translated (lower case
  for the pad's, capitalised for A's). Keep the keys' text English in the programs.
- Button labels are cut to the slot (`footer`); keep them short, about 9 letters.
- Changing an English text means changing its key in `i18n.c` too. `tools/i18n_check.py` (run by CI)
  fails on a key no source string holds any more, on a translation whose specifiers, `{TOKENS}` or
  line breaks differ from the English, and on bytes the font has no glyph for.
- Not translated: the missing-game-data screen (`nodata.c`, it has its own bitmap font and is
  shown before a language exists), the debug text on the console screen, and proper names.

## Options

The PC's settings in five tabs (`optmenu.c`): Controls, Game, Display, Sound and System, in that
order, L and R or a tap on a tab to switch. Every setting sits one step from the tab; only
Brightness Level (the PC's screen) and Buttons (`controls.c`) open a screen of their own. Most
played first: Camera and Control Type head Controls. A row another setting overrides is dim but can
still be changed (Control Type, Camera Speed and View Control with the Behind camera; Shadows on Low
quality). Rows show `< value >`, the PC's fifteen blocks for the volumes, or a small arrow for a
row that opens a screen. The tab and row last chosen are kept while the game runs.

One table in `optmenu.c` (`SETTINGS`) holds each setting: tab, field, values, what it does, what
each value does, its drawing, and when it is dim or noted. Adding a setting is one entry there and,
for a new field, one `options.txt` key.

### Cheats

A sixth tab for testing, the port's own (no PC counterpart), hidden until the Konami code is entered
on the title menu: Up, Up, Down, Down, Left, Right, Left, Right, B, A (D-pad or Circle Pad). Once the
eight directions are in, B and A are kept from the menu so the code's last two presses don't act on it
(`main.c` `konami_filter`). The code plays the dog key's pickup jingle (SE 17008) and writes
`cheats 1` to `options.txt`, so the tab stays from then on. Infinite Stamina stays on the Game tab as an
everyday setting; the tab holds:

* Infinite Ammo and Never Die, the settings.
* Give All Weapons (pause menu only): the plank, handgun, shotgun, rifle, steel pipe, great knife,
  chainsaw and hyper spray, four pickups' worth of each ammunition, and each weapon's pickup flag set so
  the one lying in the world is gone (`main.c` `CHEAT_WEAPONS_JAMES`). In Born From a Wish, Maria's
  weapons.
* Story Point: eleven saves along the story, loaded from the title or the pause menu in place of the
  game now. They are the playtest chain's saves (`tests/playtest/run_chain.sh`), each with the flags
  and items the story gives up to there, stored in `cheatsaves.c` (written by `tools/cheat_saves.py`).
* Ending (pause menu only, not in Born From a Wish): Leave, Maria, In Water and Rebirth override the
  ending decision (`prog_hotel.c` `s44_ending_decision`) until the game is turned off. Rebirth also
  gives the four ritual items, Dog the dog key and the flag its door needs, UFO the blue gem and its
  two earlier sightings; each item's pickup flag is set so it can't be taken twice. Items go with
  the game they are given in, so load a story point first and set the ending after.

## The explainer

The top screen explains the chosen setting (`optmenu.c` `explain`, `figures.c`):

- its name, centred between fading rules, and one line on what it does;
- two values with a drawing side by side: the drawings (176 x 104, animated, the value not chosen
  drawn faint), the names under them (the chosen one white over a short red rule), up to three lines
  each on what it changes in play;
- other settings as a list: each value's name, and up to two lines beside it, the chosen one on the
  red band; Language names only; the volumes as the PC's blocks; Blood Color as drops of each colour;
  Buttons as every action with its buttons;
- a note at the bottom when another setting overrides this one or something else changes it.

Text names buttons by the player's own bindings, so "Hold R" follows a remap, and Auto values by what
they come to on this console. Over the paused game the explainer has its own darker ground; with
Noise Effect chosen it leaves it out, so the grain shows.

The drawings use the touch screen's palette: thin warm grey lines, James as the map's red arrowhead,
cameras as small bodies with a pale cone for what they see, the button as its ring. They move slowly
and loop: Camera, the corridor walked under the PC's cutting shots or a trailing camera; Control
Type, the same two pushes of the stick under each style; Weapon and View Control, the button's
presses over what they do; Picture, a slanted edge in the screen's pixels, stepped or shaded;
Messages, the two screens; Flashlight, the beam's reach and strength;
Cutscene View, a shot's framing; Map, the floor zoomed in or whole; Infinite Stamina, a run's
stamina.

## Text that always fits

Every text on these screens has a box: a width and a number of lines. `font_fit_px` wraps it on
spaces in the big font when that fits, else in the small font, and only when that fails too cuts the
last line with "..." and counts it. `debug.txt` `textcheck 1` lays out every explainer and first-run
choice at start-up, in every language the pack has and with both button layouts, and writes each
cut to `textcheck.txt` with the count at the end; the UI capture fails on any cut.

## First run

Once, after the start-up logos and before the title menu (`setup.c`): Camera (Original or Behind),
then Control Type, titled Movement (Rotational or Directional Style). The second step is skipped
after Behind, since that camera moves James the way the stick points except in scripted shots. Each
step shows its two drawings on the top screen and the two choices on the touch screen, left above
left; the current value starts chosen, so A through keeps the defaults. A tap or the D-Pad chooses,
a second tap or A goes on, B goes back (dim on the first step but in its place: B on the left and A
on the right, as on the console). Choices apply at once. Then Controls: the buttons as they are
bound, in two columns on the top screen (the Circle Pad, the face buttons, the shoulders and START,
then the D-Pad's four actions and the New 3DS's own), and on the touch screen the one line that
says every button can be changed in the Options, with Back and Start. Start saves `options.txt`
with `setup 1` and `ctlseen 1`. A player who made the choices before the Controls page was there
(`setup 1` without `ctlseen`) sees that page alone once, with Start only, since the buttons moved
under them on 2026-10-31. Everything here is in the Options as well.

## 3D

The 3D row on the Options' Display tab (on by default) lets the slider give the top screen depth. The world sits
behind the screen and only what is close to the camera comes out; text, menus and pictures stay on the
screen plane. With the row off, or the slider down, the top screen is drawn as before.

## No game data

Before anything else is set up, `nodata.c` checks `sdmc:/3ds/sh23ds/` for a few files every finished
pack has (one or more from each of the packer's main steps). Without them the game has none of its
own art or type, since the PC font is in the pack too, so this screen carries its own and draws in
software into the framebuffers, ahead of citro3d. A 3DS-only screen with no PC counterpart. It tells
three cases apart:

- **Not found**: nothing of the pack there. What the packer is, the three install steps and the
  packer's address.
- **Wrong folder**: the pack found one level off (the `sh23ds` folder at the root, `3ds` inside
  `3ds`, the zip unzipped into a `sh23ds-sd` folder, Docker's `sd` folder copied whole, a
  `make_pack.sh` `pack` folder). Where it is, where it should be, and to keep any saves already in
  the right folder.
- **Incomplete**: some of the files there, others missing (a copy that stopped, a packer run that
  did not finish), or `files.txt` there without them. How many are missing, the first ones and what
  to do. Y (or tapping its prompt) shows every missing file on the touch screen.

Boot only looks for the key files, so a good card costs nothing. Once one is missing, the pack's
`files.txt` (the packer writes it last, see `tools/packer/README.md`) is compared with the card, one
`readdir` per folder rather than a `stat` per file. A pack from before the list has only its key files
checked, and the list says so.

The missing files' list: each folder as a heading (the red square, its path, how many) with its files
under it, the long names cut in the middle. The D-Pad and Circle Pad scroll it, L and R a page, and it
follows a finger; a scroll bar on the right, the rows fading under the edges while there is more, and
B goes back to the guide.

The look is the website's (`site/site.css`, and its install card `site/assets/og/install.jpg`):

- Top: black with a dull red glow, fog drifting two ways and thicker towards the ground, the
  vignette, and the port's film grain (four frames, each held for five). Over it the red mark and
  the spaced VT323 label, the heading in Libre Caslon capitals, the lede in Crimson Pro italic, then
  the steps with red numbers and the addresses in VT323.
- Bottom: the install guide's QR code inked on a memo, the game's paper with its burnt edge, under
  the footer rule and a START prompt drawn like the kit's (tapping it does the same).
- Both screens fade in from black, and out when START closes the app. A screen is drawn again only
  when its grain, fog or fade has changed, which keeps the Old 3DS at its frame rate.

The type is the website's fonts (SIL Open Font License) rasterized at the screen's sizes into
`nodata_font.h` by `tools/make_nodata_font.py`; VT323 is only sharp at sizes that are a multiple
of 5 px. The QR code is `nodata_qr.h`, made by `tools/make_nodata_qr.py`.

## Checkpoints

Each one is built, checked in Azahar with the UI capture script (`tests/ui/capture.sh`, every
state above as a screenshot), then run on a New 3DS before the next starts.

1. The kit (background, grain, rules, rows, prompts, pressed state), every existing touch screen
   drawn through it, the play page, the button labels made consistent.
2. Pause, options, save files, title, levels, movies, messages and questions moved to the rule.
3. Items with the model on top, memos, the map page, puzzle panels, game over and results; the old
   text-console copies of these screens taken out of `main.c`.
