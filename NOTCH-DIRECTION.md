# Notch direction: Joey’s Home

This branch is one of four notch directions, each on its own branch, all cut from `ui-rennovation`:
`island`, `drawer`, `quiet-wings`, `joeys-home`. They share the same notch core (`notch-core`) and differ in
`ui/notch.html`, a few constants at the top of the notch section in `JoeyListens.swift`, their settings rows and prefs.

Build and run as usual: `git checkout joeys-home && ./build.sh`. Every branch builds the same `JoeyListens.app`, so the
last one you build is the one installed.

## The idea

The notch is Joey’s face: two pixel eyes, one either side of the camera. At rest the eyes are shut and the notch looks
like a notch. The eyes are the status (wide when listening, glancing at the work, happy when done, crossed on an
error, shut while dictating, "z" when paused), and everything Joey says goes in a paper speech bubble with its tail
pointing at the camera. Background agents are tiny helper faces beside the notch. In One-Bit: VT323, white eyes on the black
notch, white paper bubbles. Text size (A, A+, A++) grows the bubble and its words. Every other window is unchanged.

## The 20 screens

| # | Screen | State |
|---|--------|-------|
| 01 | First run | Built. Wide eyes and a bubble: "Oh! Hello. I’m Joey. I live in your notch." with the shortcut and a "Hi, Joey" key. Joey says it out loud once (Settings, "Say hello out loud"). |
| 02 | Permissions | Built. Eyes look up at the menu bar; the bubble lists Microphone, Speech, Accessibility and Screen Recording, and ticks each one (□ to ✓) the moment it is turned on. Show me how opens that permission's pane in System Settings with JoeyListens's switch pointed at (setup's own helper). |
| 03 | Rest and peek | Built. Shut eyes at rest (plain notch); on hover the eyes open and look toward the pointer. Click to talk. |
| 04 | Listening | Built. Wide eyes, your words in the bubble, a meter on the right wing. |
| 05 | Typing | Built. A bubble with a field; Joey looks down at it. |
| 06 | Thinking and working | Built. Eyes up while thinking; while working they look at the window Joey is working in (left, right or down, from where it sits on screen), cells run on the right wing, and the step is in the bubble. Point at Joey while it works for Stop and Keep working in Agents (⌃⌥↩), which hands the running ask to the Agents window. |
| 07 | Answer | Built. The answer streams in the bubble; happy eyes when done; it folds when you move on. |
| 08 | Long answer | Built. The bubble grows and scrolls, with Pin, Copy, Ask more and Open in Chats. Pin (or ⌘↩) puts the answer on the desktop as a paper note that stays after a restart; the menu has Bring Pinned Notes Forward. |
| 09 | Ask before acting | Built. Raised eyebrow; the bubble shows exactly what it will do and the keys. After 20 seconds unanswered it shrinks to a ? over one eye; pointing at Joey brings it back. The core still lapses cards after 60 seconds; a lapsed one keeps the ? and hovering offers Ask again. |
| 10 | Pick one | Built. Numbered options in the bubble; click, say it, or press its number while typing. |
| 11 | Drawing on screen | Built. Joey's eyes follow the pen as it draws, the right wing says 2/4, and pointing at Joey opens the step in the bubble with ← Back, Done and Next →. A one-step drawing gets Got it. |
| 12 | Background agents | Built. One helper face per agent (busy, waiting, done); point at one for its own bubble. |
| 13 | Agent needs you | Built. That helper inverts with wide eyes and speaks from a small bubble under the helpers, with Later and Answer. |
| 14 | History | Built. Scroll down on the notch and Joey lists recent chats in the bubble; click one to read it, Pin it, or Open in Chats, which opens that exact chat. ⌘O opens Chats. |
| 15 | Dictation | Built. Eyes shut, meter and fn on the right wing; the bubble shows the words as they are heard ("Cleaning up…" under them while cleanup runs), and nothing older ever shows over it. |
| 16 | Meeting Copilot | Built. Joey looks down as if taking notes, with a record dot and clock. Point at Joey for a whisper bubble: the last line heard and What should I say? (⌘↩). The copilot's suggested replies appear in the bubble, and a new one pops up by itself for 25 seconds. Open copilot opens the Meeting window. |
| 17 | Full screen and other displays | Built. Without a notch Joey is a small floating face. During full-screen video Joey keeps out of sight unless he is listening, needs you or is speaking (Settings, "Stay out of full-screen video"). |
| 18 | Errors | Built. Crossed eyes, "Oops." and the reason, what you asked, and Ask again. When the connection drops, the wing says offline and Joey waits with one eye open: "When it’s back I’ll ask again", with Don’t. Back online, he asks once by itself. |
| 19 | Settings | Built. A "Notch: Joey’s Home" group: Lively or Calm, eyes follow the pointer, helpers for agents, say hello again. macOS Reduce Motion keeps every expression still. |
| 20 | Menu bar and pause | Built. Paused, Joey's eyes shut with a small z; hovering says how to wake it. |

## Added after the first pass

| Screen | Status |
|---|---|
| Drop a file on the notch | Built. Dragging a file over the notch opens Joey's eyes wide and a bubble with a dashed place: "Ooh, a file? Let go, and ask me about it." Letting go opens the bubble with the file's name above the field ("Ask about report.pdf"); Return sends the question with the file's path, as the box's own drop does. × on a file, or esc, lets go of it. Up to 12 files. Joey meets a dragged file below the menu bar: within about 150 px of the notch the bubble opens and the whole area takes the drop, so the pointer never reaches the screen's top edge, where macOS opens Mission Control. |
| Chats, Agents and Settings windows | Built. Open in Chats, a helper's Open or Answer, and Settings open the app's real windows in ui-rennovation's white One-Bit Desktop look. Yesterday's black `onebit.css` restyle is gone. |

## Keys

- ⌘↩ pins the answer (or the chat you're reading) to the desktop; in a meeting it asks what to say.
- ⌃⌥↩ moves the running ask to Agents. ⌘O opens Chats. esc closes the bubble.

## Nothing here needed a change in joeylistens.py

Keep working in Agents calls the app's existing move (the box's ⌃⌥↩, `MainMove` in joeylistens.py). Show me how calls setup's
existing permission helper. Both were already there; the notch now reaches them.

## What was not checked here

The branch was built without a Mac. `JoeyListens.swift` passes `swiftc -typecheck` on macOS 26 in GitHub Actions
(`.github/workflows/swift-typecheck.yml`), and `ui/notch.html` runs through every state in a headless DOM without
errors. Nobody has looked at it on a real screen yet, so spacing and timing may need a pass.
