# Notch direction: Joey’s Home

This branch is one of four notch directions, each on its own branch, all cut from `ui-rennovation`:
`island`, `drawer`, `quiet-wings`, `joeys-home`. They share the same notch core (`notch-core`) and differ in
`ui/notch.html`, a few constants at the top of the notch section in `Atticus.swift`, their settings rows and prefs.

Build and run as usual: `git checkout joeys-home && ./build.sh`. Every branch builds the same `Atticus.app`, so the
last one you build is the one installed.

## The idea

The notch is Joey’s face: two pixel eyes, one either side of the camera. At rest the eyes are shut and the notch looks
like a notch. The eyes are the status (wide when listening, glancing at the work, happy when done, crossed on an
error, shut while dictating, "z" when paused), and everything Joey says goes in a paper speech bubble with its tail
pointing at the camera. Background agents are tiny helper faces beside the notch. In One-Bit: VT323, black and white,
no colour. Every other window is unchanged.

## The 20 screens

| # | Screen | State |
|---|--------|-------|
| 01 | First run | Built. Wide eyes and a bubble: "Oh! Hello. I’m Joey. I live in your notch." with the shortcut and a "Hi, Joey" key. Joey doesn't blink awake on a schedule or say it aloud. |
| 02 | Permissions | Built. Eyes look up at the menu bar; the bubble asks with the core's keys (Open Settings). "Show me how" with Joey pointing at each switch in System Settings is not built. |
| 03 | Rest and peek | Built. Shut eyes at rest (plain notch); on hover the eyes open and look toward the pointer. Click to talk. |
| 04 | Listening | Built. Wide eyes, your words in the bubble, a meter on the right wing. |
| 05 | Typing | Built. A bubble with a field; Joey looks down at it. |
| 06 | Thinking and working | Built. Eyes up while thinking; while working they glance side to side (Lively) and cells run on the right wing; the step is in the bubble. Joey can't look at the actual window it works on: the core doesn't send its position. |
| 07 | Answer | Built. The answer streams in the bubble; happy eyes when done; it folds when you move on. |
| 08 | Long answer | Built. The bubble grows and scrolls, with Copy, Ask more and Open in Chats. Pinning a bubble to the desktop (⌘↩) is not built. |
| 09 | Ask before acting | Built. Raised eyebrow; the bubble shows exactly what it will do and the keys. After 20 seconds unanswered it shrinks to a ? over one eye; pointing at Joey brings it back. The core still lapses cards after 60 seconds; a lapsed one keeps the ? and hovering offers Ask again. |
| 10 | Pick one | Built. Numbered options in the bubble; click, say it, or press its number while typing. |
| 11 | Drawing on screen | Partial. The bubble goes away and Joey looks down; the eyes can't follow the pen and there are no step controls. |
| 12 | Background agents | Built. One helper face per agent (busy, waiting, done); point at one for its own bubble. |
| 13 | Agent needs you | Built. That helper inverts with wide eyes and speaks from a small bubble under the helpers, with Later and Answer. |
| 14 | History | Built. Scroll down on the notch and Joey lists recent chats in the bubble; click one to read it; ⌘O opens Chats. Asking "what did we talk about?" goes to Joey's brain as usual. |
| 15 | Dictation | Built. Eyes shut, meter and fn on the right wing, no bubble. |
| 16 | Meeting Copilot | Partial. Joey looks down as if taking notes, with a record dot and clock. Suggestions stay in the Meeting window (no ⌘↩ whisper bubble). |
| 17 | Full screen and other displays | Partial. Without a notch Joey is a small floating face (core). It doesn't hide during full-screen video. |
| 18 | Errors | Built. Crossed eyes, "Oops." and the reason, what you asked, and Ask again (resends it). |
| 19 | Settings | Built. A "Notch: Joey’s Home" group: Lively or Calm, eyes follow the pointer, helpers for agents, say hello again. macOS Reduce Motion keeps every expression still. |
| 20 | Menu bar and pause | Built. Paused, Joey's eyes shut with a small z; hovering says how to wake it. |

## Added after the first pass

| Screen | Status |
|---|---|
| Drop a file on the notch | Built. Dragging a file over the notch opens Joey's eyes wide and a bubble with a dashed place: "Ooh, a file? Let go, and ask me about it." Letting go opens the bubble with the file's name above the field ("Ask about report.pdf"); Return sends the question with the file's path, as the box's own drop does. × on a file, or esc, lets go of it. Up to 12 files. |
| Chats, Agents and Settings windows | Built. Open in Chats, a helper's Open or Answer, and Settings open the app's real windows. They now wear the One-Bit look too (black and white, VT323), from `ui/onebit.css`; Settings, Box & Display, "One-Bit look for Chats and Settings" switches it off. |
