# Things to change: JoeyListens (JoeyListens) in One-Bit Desktop

This folder is a plan, not code. Nothing in the app changes until the work below is done on its own branch.

One-Bit Desktop is the look picked on 13 Dec 2026 from the design canvas: a 1980s black and white desktop. Paper is white, ink is black, and one grey is kept for quiet text. Windows have striped title bars, 1px borders and 2px hard shadows. Everything is set in the VT323 pixel face. Colour, blur, glow and soft motion all go.

The rule that drives every decision below: **state used to be shown with colour and glow, so in One-Bit it is shown with shape, pattern and line weight.**

| Sheet | What it shows |
|---|---|
| [01-overview.svg](01-overview.svg) | The whole desktop with every surface at once, numbered |
| [02-answer-box.svg](02-answer-box.svg) | The answer box today next to the same box in One-Bit, part by part |
| [03-states.svg](03-states.svg) | Minimized, listening, locked, thinking, done, safe mode and notices |
| [04-screen-drawings.svg](04-screen-drawings.svg) | How the five drawing colours become line styles, plus labels, the working panel and the callout |
| [05-menu-bar.svg](05-menu-bar.svg) | The pixel menu bar icon, its four states, and the two menu options |
| [06-other-windows.svg](06-other-windows.svg) | Settings, setup, the agent shelf, Meeting Copilot and the notice |
| [07-tokens.svg](07-tokens.svg) | Inks, patterns, type sizes, borders, shadows and motion |
| [menubar-icon-16x14.svg](menubar-icon-16x14.svg) | The menu bar icon itself, ready to turn into a template PNG |

The sheets are SVG with the font embedded, so they open in any browser and on GitHub. The red text and numbered red dots are notes for us, not part of the design.

Line numbers below are from `main` at commit `61cc27d`.

---

## 1. The whole desktop

![The whole desktop in One-Bit](01-overview.svg)

Every surface the user can see is listed here, with the sheet that covers it:

1. The menu bar icon and menu (sheet 05)
2. The answer box (sheet 02)
3. The composer at the bottom of the box (sheet 02)
4. Drawings on the screen (sheet 04)
5. The working panel and the step callout (sheet 04)
6. The voice pill while dictating (sheet 03)
7. The agent shelf, settings, setup, meeting panel and notice (sheet 06)
8. The tokens underneath all of it (sheet 07)

---

## 2. Tokens and the base layer

![Tokens](07-tokens.svg)

### Today
- `ui/tokens.css` holds about 60 palette channels (`--blue-rgb`, `--sky-rgb`, `--glow-rgb`...) and the semantic tokens (`--fg`, `--fg2`, `--card`, `--line`, `--accent`, `--glow`...), with a light set and a `prefers-color-scheme: dark` set.
- `loadPage` (JoeyListens.swift:1120) pastes the file into every page at the `/*TOKENS*/` marker.
- The overlay pages (`ui.html`, `agents.html`, `meeting.html`) are always dark and map their own `--fg`, `--card`... in their `:root`.
- `tests/test_design_ratchet.py` lets the count of raw colour literals in `ui/*.html` only go down (baseline 39).

### Change
- Keep every token **name**, so no page breaks. Change only the values.
- Three inks: ink `#000000`, paper `#FFFFFF`, quiet `#555555`.
  - `--fg`, `--line`, `--accent`, `--danger`, `--warn`, `--ok-text`: ink.
  - `--bg`, `--card`, `--ctl`, `--field`, `--pop`: paper.
  - `--fg2`, `--fg3`: quiet. `#555555` on white is 7.5:1, so it passes contrast.
  - `--glow`, `--well`, `--sel`, `--track`: replaced by patterns (below) or by plain ink/paper.
- The dark-mode block maps to the **same** values. One-Bit has no dark variant.
- The overlay pages drop their dark `:root` remapping and use the same tokens.
- Add pattern tokens as tiny inline SVG data URIs, so they need no files:
  - `--pat-25` (25% dither): hover, default fills
  - `--pat-50` (50% dither): progress bars, highlight, selection under drag
  - `--pat-dots`, `--pat-hatch`: green and red fills in drawings, error rows
  - `--pat-stripe`: title bars
  - `--pat-desk`: empty space and previews
- Shape tokens: `--bw: 1px` border, `--ring: 3px` focus and default ring, `--shadow: 2px 2px 0 #000`, radius 0 for windows, 7px for buttons, 8px for the voice pill.
- Motion tokens: `--t-fast: 0ms`, `--t-base: 120ms`, `--t-slow: 240ms`, and every `--ease` and `--spring` becomes a `steps(n)` timing function. Nothing glides; things snap or step. Keep honouring Reduce Motion.
- Delete the palette channels nobody uses afterwards, but only once the ratchet test still passes.

### The font
- Bundle **VT323** (SIL Open Font License 1.1). Put `OFL.txt` in `licenses/` next to `Plip.txt`.
- Pages are loaded with `loadHTMLString(..., baseURL: nil)` (JoeyListens.swift:1127), so a page cannot fetch a font file by URL. Two options:
  1. Inline it: a `@font-face` with a base64 subset in `tokens.css` (about 46 KB for Latin, which is what these sheets use).
  2. Register it once in Swift with `CTFontManagerRegisterFontsForURL` from `Contents/Resources`, and use `font-family: "VT323"` in CSS. This also makes it available to native views. **Recommended**, because the Swift views need it too.
- `build.sh:26` copies `ui/*.html ui/*.js ui/*.css` only. Add a line to copy the font into `Contents/Resources`. (This folder, `ui/things-to-change/`, is not copied, so it never ships.)
- **Glyph gaps.** VT323 has no `⌃ ⌥ ⌘ ⇧ ✓ → ▸ ●`. The app shows shortcut keys in settings, setup and the menu. Fix:
  - Key names: draw small pixel key caps as inline SVG, or spell them out ("Option").
  - Ticks, arrows and dots: draw them as pixel SVG icons (see sheets 02 and 03).
  - The font stack falls back to `SF Mono` for anything else.
- **Other scripts.** VT323 is Latin only. Answers in Telugu, Hindi, Chinese and so on must still fall back to the system font. Keep `font-family: "VT323", "SF Mono", system-ui`.
- Size: VT323 runs small, so body text goes from 13px to 19 to 21px. Sizes on sheet 07.

---

## 3. The answer box (`ui/ui.html`)

![The answer box today and in One-Bit](02-answer-box.svg)

### Today
- Native glass: `NSVisualEffectView`, `.hudWindow`, forced dark, 18px corners with a mask image (JoeyListens.swift:4324 to 4330), plus a tint view.
- Inside, `#card` holds `#head` (the orb canvas, `#status`, `#agents-pill`, `#mode` "Full access", `#fold`, `#x`), `#updated`, `#dictwave`, `#thread`, `#lock`, `#check`, `#pointbar`, `#comp` and `#modewhy` (ui.html:459 to 471).
- Asks are blue bubbles with 16/16/5/16 corners. Steps are 5px round dots. Font is `-apple-system` 13px.

### Change (numbers match the sheet)
1. **Window.** Remove the glass, mask and tint in Swift. Make the panel opaque white, square, with a 1px black border and a 2px black shadow drawn in CSS (turn off the native `hasShadow`, which is soft). Draw a 22px striped title bar in HTML with the title "JoeyListens" (later "JoeyListens") in the middle, the close box on the left (was `#x` on the right) and the fold box on the right (was `#fold`). The title bar is also the drag handle.
2. **Status.** The orb becomes an 8-square busy ring: eight small squares round a circle, one filled square walking round in steps. `orbs.js` (1152 lines) is replaced by a much smaller pixel version that keeps the same states: breathing, listening, thinking, done.
3. **Mode.** `#mode` becomes a tag: white with a 1px border for Safe mode, solid black with white text for Full access. `#agents-pill` becomes an outlined tag "1 agent".
4. **Ask bubbles.** `.q` loses the blue fill and odd corners. It becomes a white box, 1px border, 2px hard shadow, right aligned.
5. **Answer text.** VT323 at 21px on 23px lines, ink on paper. Links are underlined, never coloured.
6. **Steps.** `.step` dots become 5px squares: filled when done, hollow when pending, hollow and quiet when not reached. "Replay drawing" is an underlined text button.
7. **Point bar.** The "Marked" chip gets a 50% dither thumbnail frame and a square close box. The hint is quiet grey.
8. **Composer.** The field is an inset box (1px border, double line on the top and left) with a blinking block caret. The model picker is a rounded button with a drawn triangle (VT323 has no `▾`). Point and mic are square pixel icons in rounded buttons.
- Resize grip: three diagonal lines in the bottom-right corner, drawn in CSS.
- Scrollbars: a 1px-bordered track with a 50% dither thumb, styled with `::-webkit-scrollbar`.
- Text selection: inverted (white on black).

---

## 4. States of the box and the voice pill

![Box and voice pill states](03-states.svg)

| State | Today | One-Bit |
|---|---|---|
| Minimized (`body.tiny.folded`, ui.html:45) | 36px glass circle with the orb | 36px white square, 1px border, busy ring inside. With "More info when minimized", a small window showing the status line |
| Listening (`body.dictate`) | Pill with orb and a blue wave | 8px-radius pill with a 2px shadow, an animated barber-pole strip, black bars for the level, a pixel mic. The transcript shows below in an inset field |
| Locked (`body.dictate.locked`, ui.html:112 to 116) | Orange ring round the pill | 3px black border on the same pill and a pixel padlock |
| Thinking | Glowing dot ring | Busy ring, "Thinking…", and a 50% dither progress bar when progress is known |
| Done (`#check`) | Green check that pops in | A drawn pixel tick in a 2px box, no animation beyond one step |
| Safe mode / notices (`#updated`, `#modewhy`) | Grey pill, faint bar | Outlined tag for Safe mode. Notices sit in a box with a 1px dotted border |

Rules: no blur, no glow, no colour. Animations use `steps()` or SVG `calcMode="discrete"`. Busy is always the walking square. Listening is always the barber pole.

---

## 5. Drawings on the screen (Swift: `DrawingView`, `DrawingCalloutView`)

![Screen drawings](04-screen-drawings.svg)

### Today
- `DrawingView` (JoeyListens.swift:1465) draws the `[DRAW:…]` shapes over any app.
- Colours come from a map at JoeyListens.swift:1942: red, blue, green, yellow and white become system colours.
- Text is written in Noteworthy-Bold (JoeyListens.swift:1946), with STIX for maths symbols.
- The prompt in `joeylistens.py` gives the colours meaning: green is right, red is a mistake, yellow is look here, white is axes, blue is everything else.
- Fills are translucent tints. `DrawingCalloutView` (JoeyListens.swift:1762) is a dark card with a notch and Back/Next.

### Change
Keep the five colour words in the prompt, so `joeylistens.py` does not change and old drawings still work. Change only how Swift draws them:

| Colour | Means | One-Bit stroke | Fill |
|---|---|---|---|
| blue | default mark | solid, 3px | 25% dither |
| yellow | look here | solid, 6px (heaviest) | 50% dither |
| green | right | dotted 3px (round dots), plus a small tick box at the end | dots |
| red | mistake | dashed 3px (10 on, 6 off), plus a small cross box at the end | hatch |
| white | axes | 1px hairline | none |

- **Halo.** Every stroke is drawn twice: first white at width + 4, then black. This keeps one ink readable on both light and dark apps. It is the single most important change in this area.
- **Why dots and dashes for right and mistake:** they must still differ for people who cannot tell red from green, and for a black and white screen.
- **Fills** become `NSColor(patternImage:)` from the same patterns as the tokens, at the same bounds, so the app behind still shows through the gaps.
- **Labels** become white tags with a 1px black border, VT323 at 19px. Noteworthy-Bold goes. Keep STIX as the fallback for maths symbols VT323 lacks.
- **Working panel** (the whiteboard text lines) becomes a plain One-Bit window without a close box.
- **Callout** becomes a white card, 1px border, 2px hard shadow, square notch. "Step 2 of 3" in quiet grey. Back is a plain button; Next is the default button with the thick ring.
- `ui/drawing-math.html` (the maths renderer) uses black ink and VT323 for text, with the maths font kept for formulas.

---

## 6. The menu bar (Swift: `MenuBar`, JoeyListens.swift:7488)

![Menu bar](05-menu-bar.svg)

### Today
- The status item uses the SF Symbol `waveform` (JoeyListens.swift:7492). "Ask Joey" in the menu uses it too (JoeyListens.swift:7516).
- The menu is a native `NSMenu`. Its first line reads "JoeyListens is paused" or "Hold {keys} and talk". Items include Ask Joey, Paste Last Dictation, Dictation History…, Agents…, Meeting Copilot…, Pause/Resume JoeyListens, Settings…, Report Feedback… and Quit JoeyListens.

### Change
- Replace the symbol with the 16 x 14 pixel icon in this folder. Export PNGs at @1x (16 x 14) and @2x (32 x 28), set `isTemplate = true`, no anti-aliasing. macOS then paints it black on a light menu bar and white on a dark one by itself.
- Give the icon four states, swapped by the code that already knows them:
  - idle: the plain face
  - listening: the face fills in
  - working: three dots step along beside it
  - paused: two bars beside it
  Today the icon only dims when paused, so this also adds information.
- **Option A (recommended first): keep the native menu.** No risk to keyboard use or VoiceOver. Only the icon changes, so the menu itself will not look one-bit.
- **Option B (later, if wanted): a drawn pulldown.** An `NSPanel` under the icon, drawn like the box: white, 1px border, 2px shadow, VT323, inverted highlight row, dithered separators. This costs real work for keyboard navigation and VoiceOver, and key names must be spelled out or drawn.

---

## 7. Settings, setup and the other windows

![Other windows](06-other-windows.svg)

### Settings (`ui/settings.html`, window at JoeyListens.swift:7706)
- Today: under-window glass behind a web view; a sidebar `<nav>` with coloured `.ni` icons; groups of `.row`s with `.sw` switches and `.seg` segmented controls; follows light and dark.
- Change:
  - Remove the glass (`NSVisualEffectView` at JoeyListens.swift:7712). Opaque white window.
  - Draw the striped title bar in HTML: the native title bar is already transparent and hidden, so keep the traffic lights hidden and draw a close box and zoom box instead, or keep the native buttons over the stripes (decide in step 1 of the order below).
  - Sidebar rows: pixel icon in a small square plus the name; the selected row is inverted.
  - Groups are 1px boxes with dotted row dividers.
  - `.sw` switches become pixel slide switches: a 1px box with a square knob, black knob on the left when off, track filled black with a white knob on the right when on (changed 14 Dec 2026 from the crossed box).
  - `.seg` becomes joined boxes with the picked one inverted.
  - `.btn` becomes the rounded One-Bit button; the main action on a page gets the thick ring.
  - The settings rows shown on the sheet are an example of the look, not the exact list on that page.
  - Usage and Memory pages: stats in large VT323 numbers, bars as 50% dither fills.
  - The "JoeyListens" about page: the pixel face instead of the colour app icon.

### Setup (`ui/onboarding.html`, window at JoeyListens.swift:6638)
- Remove the glass (JoeyListens.swift:6644). "Meet Joey" becomes the window title in the stripes.
- The pixel face sits above "Pick an AI".
- `.opt` choices (Claude, Codex, Devin, Pi, Custom server) become boxed rows with round radio buttons; the picked row gets a 2px border.
- "Get Started" and "Continue" are default buttons; "Skip Setup" is an underlined text button.
- Permission rows ("Allow") use the same boxed rows and plain buttons.

### Agent shelf (`ShelfPanel`, JoeyListens.swift:6076, and `ui/agents.html`)
- Glass chips become white cards with a 1px border and 2px shadow. Running agents show the busy ring; finished ones a tick box.
- The Agents page uses the same window, groups and buttons as settings.

### Meeting Copilot (`ui/meeting.html`, panel at JoeyListens.swift:8450)
- Remove the hudWindow glass and 18px corners (JoeyListens.swift:8457 to 8458). One-Bit window with the title in the stripes.
- The header orb becomes the barber-pole strip while listening and the busy ring while preparing. Pause is a plain button with two bars; End is an inverted button.
- The minimized "pillow" (`#pillow`) becomes the same pill as dictation.
- Suggestions are quiet grey under the transcript line they answer.

### Notice (JoeyListens.swift:7136 to 7141)
- Keep the 72px height and position. Remove the glass. White box, 1px border, 2px shadow, pixel face on the left, a title line and a quiet second line.

### Other glass and gradients to remove
- Radial orb disc and glow gradients: JoeyListens.swift:2982, 3574 and 6333.
- The faint-to-full ink gradient on the pointer line: JoeyListens.swift:7347. Becomes a solid haloed line.
- The guide `hudWindow` glass: JoeyListens.swift:6363.

---

## 8. Tests to update

- `tests/test_design_ratchet.py`: should pass as is. If the patterns are written as inline SVG in pages instead of in `tokens.css`, the count of raw colours goes up and the test fails. That is the point: keep patterns in `tokens.css`. Lower `BASELINE` as raw colours are removed.
- `tests/contrast.html`: the box contrast check. Every pair is now ink on paper (21:1) or quiet on paper (7.5:1), so it should get simpler.
- The `tests/shoot_*.py` screenshot scripts (`shoot_boxlook.py`, `shoot_drawing.py`, `shoot_settings.py`, `shoot_motion.py`, `shoot_update_notice.py` and the rest) will all show the new look. Re-shoot them and check each by eye against these sheets.
- Add one new check: every page's computed text colour is `#000000` or `#555555`, and no element has a `backdrop-filter` or a box shadow with blur.

---

## 9. Order of work

Each step leaves the app working, so it can stop after any step.

1. **Tokens and font.** Change `tokens.css` values, add pattern and shape tokens, bundle and register VT323, add the licence. Pages turn black and white straight away, even before the layouts change.
2. **Answer box.** Remove the glass in Swift; restyle `ui.html`; replace the orb with the pixel busy ring.
3. **Voice pill and states.** Listening, locked, minimized, done.
4. **Screen drawings.** Line styles, halo, pattern fills, labels, working panel, callout.
5. **Menu bar icon.** Template PNGs and the four states. (Option A.)
6. **Settings and setup.**
7. **Agents, Meeting Copilot, notice.**
8. **Tests and screenshots.** Re-shoot, compare with these sheets, lower the ratchet baseline.
9. **Later, separately:** Option B menu, if wanted.

The rename to JoeyListens (window titles, menu items, "Ask Joey…", "Meet Joey") is a separate change. It touches the same strings, so doing it right after step 8 avoids two rounds of screenshots.

---

## 10. Open decisions

- **Native traffic lights or drawn close and zoom boxes** on settings and setup windows. Drawn boxes look right; native ones keep standard behaviour. Suggested: drawn boxes, wired to the same actions.
- **Menu option A or B.** Suggested: A now, B only if the native menu feels out of place.
- **Font loading.** Suggested: register VT323 in Swift so native views and pages share it.
- **Answer text size.** 21px VT323 reads well but fits fewer words. A setting for text size (A, A+, A++) is shown on sheet 06 as an option.
- **Light-only.** One-Bit has no dark mode. If dark is wanted later, it is an inverted set of the same three inks (white ink on black paper), which the token layout already allows.
