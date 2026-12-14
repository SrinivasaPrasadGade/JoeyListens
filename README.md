<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.svg">
    <img src="docs/readme/hero-light.svg" width="100%" alt="Joey's two giant pixel eyes look out from the notch. Your whole Mac, one sentence away. Hold. Say it. Let go.">
  </picture>
</p>

**JoeyListens** lives in your Mac's notch as **Joey**. Hold <kbd>⌃ control</kbd> <kbd>⌥ option</kbd> <kbd>space</kbd>, say what you need, let go. Joey moves your windows, finds your files, reads your screen and gets it done.

`LEARNS AS YOU USE IT` &nbsp; `FAST` &nbsp; `NO API KEY` &nbsp; `FREE AND OPEN SOURCE` &nbsp; `MIT`

<sub>Built on [Atticus](https://github.com/SaarthurR/atticus-mac) by SaarthurR (MIT).</sub>

<img src="docs/readme/demo-intro-comic.svg" width="100%" alt="Joey wakes up, opens Spotify, answers a sum, points at Night Shift and types a note">

<h2><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/sec-01-dark.svg"><img src="docs/readme/sec-01-light.svg" width="100%" alt="01 SAY IT"></picture></h2>

| You say | Joey |
|---|---|
| *"Code on my big screen, Chrome and Terminal on the laptop."* | Arranges three windows across two displays. |
| *"Open Spotify."* · *"Open Gmail."* · *"Terminal on the left."* | Runs instantly, with no AI at all. |
| *"What's 16 times 5?"* | Answers instantly, with no AI at all. |
| *"Play Blinding Lights by The Weeknd."* | Starts it in Spotify in about a second. |
| *"Find my notes about the Tokyo trip."* | Searches your files by what's inside them. |
| *"What's wrong with this code?"* | Looks at your screen and answers in a line. |
| *"Move my dentist appointment to 4."* | Shows the change on a card. Adding is immediate; moving or deleting asks first. |
| *"Find me a desk lamp under $30 on Amazon."* | Works in Chrome behind your apps. |
| *"Where do I turn on Night Shift?"* | Points at the exact spot on your screen. |
| *"When I say focus mode, close Slack and open my to-do list."* | Remembers it, even said as a full sentence. Next time, two words do it all. |

<h2><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/sec-02-dark.svg"><img src="docs/readme/sec-02-light.svg" width="100%" alt="02 CIRCLE IT"></picture></h2>

<img src="docs/readme/demo-circle-comic.svg" width="100%" alt="Circling part of a photo and asking what it is">

*"What is this?"* Hold the shortcut, circle anything on your screen and ask. Joey looks at what you circled and answers. Works on photos, pages, code, anything you can see.

<h2><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/sec-03-dark.svg"><img src="docs/readme/sec-03-light.svg" width="100%" alt="03 HAND IT OFF"></picture></h2>

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/readme/demo-arrange-comic.svg" width="100%" alt="Spotify moves left and Chrome right"><br>
      <b>ARRANGE WINDOWS.</b> <i>"Spotify on the left, Chrome on the right."</i> Joey moves and sizes them in one go.
    </td>
    <td width="50%" valign="top">
      <img src="docs/readme/demo-pdf-comic.svg" width="100%" alt="Three photos become one PDF"><br>
      <b>HAND OFF A JOB.</b> <i>"Turn these photos into one PDF."</i> An agent does the whole job in the background and hands you the file.
    </td>
  </tr>
</table>

<h2><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/sec-04-dark.svg"><img src="docs/readme/sec-04-light.svg" width="100%" alt="04 EVERYTHING ELSE"></picture></h2>

| | |
|---|---|
| **LEARNS** | Ask once and it works out the steps. Ask again and it runs in a blink, with no AI. |
| **SEES** | Ask about anything on your screen. Point or circle with your mouse while you hold the shortcut. |
| **TEACHES AND DRAWS** | "Teach me…" points at each spot. "Explain this and draw it" sketches as it talks, with Back and Next. |
| **PICKS THE MODEL** | Easy asks go to a quick model, harder ones to a stronger one. Settings → Intelligence. |
| **DICTATES** | Hold <kbd>fn</kbd>, talk, let go. Your words land in any text field, cleaned up. |
| **PINS** | <kbd>⌘</kbd> <kbd>↩</kbd> keeps a long answer on your desktop as a paper note. |
| **WAKES** | Turn on the wake word and say "Hey Joey". |
| **RUNS AGENTS** | Big jobs run behind your apps. <kbd>⌃</kbd> <kbd>⌥</kbd> <kbd>↩</kbd> moves a running ask to Agents. |
| **SITS IN MEETINGS** | Meeting Copilot answers and takes notes, saved on your Mac. <kbd>⌘</kbd> <kbd>↩</kbd> for what to say next. |
| **WATCHES** | "Tell me when Codex is done." "Every weekday at 8, summarize my calendar." |
| **USES YOUR PLAN** | Claude, Codex (ChatGPT), Devin, Pi or a [local model](docs/GUIDE.md#use-a-local-model). No API key. |
| **ASKS FIRST** | Deletes, sends and purchases wait for your yes. |

Every feature in detail: **[the guide](docs/GUIDE.md)**.

<h2><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/sec-05-dark.svg"><img src="docs/readme/sec-05-light.svg" width="100%" alt="05 INSTALL"></picture></h2>

```sh
curl -fsSL https://raw.githubusercontent.com/SrinivasaPrasadGade/JoeyListens/ui-rennovation/install.sh | bash
```

Needs **macOS 26** (Apple's on-device speech), Apple's command line tools (`xcode-select --install`) and an AI client: Claude Code on a Claude plan, Codex on a ChatGPT plan, Devin, Pi or a local model. Setup asks for Microphone, Speech, Accessibility and Screen Recording. Nix: `nix run github:SrinivasaPrasadGade/JoeyListens`. More in the [install guide](docs/GUIDE.md#install).

> **On Windows?** [@FindlayHi](https://github.com/FindlayHi) built **[Atticus for Windows](https://github.com/FindlayHi/atticus-windows)**.

<h2><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/sec-06-dark.svg"><img src="docs/readme/sec-06-light.svg" width="100%" alt="06 PRIVACY"></picture></h2>

Speech is turned into text on your Mac, and audio never leaves it. Anonymous usage counts send a random ID and feature names, never your words, files or screen. Turn them off in Settings → Account & Access. [Full details](docs/GUIDE.md#anonymous-usage).

<h2><picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/sec-07-dark.svg"><img src="docs/readme/sec-07-light.svg" width="100%" alt="07 BUILD IT"></picture></h2>

Clone the repo and run `./build.sh` after each change. Tests: `python3 joeylistens.py --selftest` and `python3 -m unittest discover -s tests -v`, with a scratch `JOEYLISTENS_DIR`. Keep personal settings, credentials and runtime state out of commits.

`JoeyListens.swift` the app (hotkey, speech, overlay) · `joeylistens.py` the brain (fast commands, system prompt, helpers) · `ui/` the notch, setup and Settings pages

<img src="docs/readme/rule.svg" width="100%" alt="">

<sub>**LICENSE.** MIT. See `LICENSE`. Third-party licenses are in `licenses/`. `ui/orbs.js` is from [thinking-orbs](https://github.com/Jakubantalik/thinking-orbs) (MIT, Jakub Antalik). Hands ideas adapted from [Plip](https://github.com/hussainn7/plip-oss) (MIT) and [Cua Driver](https://github.com/trycua/cua) (MIT).</sub>
