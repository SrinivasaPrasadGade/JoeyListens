# Mac checklist: Joey's Home

About ten minutes on a Mac with a notch. Build with `git checkout joeys-home && ./build.sh`, then open JoeyListens.

1. **First run.** Settings, Notch: Joey's Home, Say hello again, Show again. Joey's eyes open wide, the bubble says hello, and Joey says it out loud once.
2. **Short answer.** Hold the shortcut, ask "what's 16 times 5". The answer sits in the bubble; the eyes go happy.
3. **Long answer and Pin.** Ask "explain how a notch display works". Press ⌘↩ (or Pin): a paper note stays on the desktop. Quit and reopen JoeyListens: the note is still there.
4. **Text size.** Settings, Text size A++. The bubble and its words grow; set it back to A.
5. **Eyes on the work.** Ask Joey to do something in Safari with the window on the right of the screen. While he works, his eyes look right.
6. **Move to Agents.** Ask something long, point at Joey while he works, press Keep working in Agents.
7. **Recent asks.** Scroll on the notch. Pick one, then Open in Chats: that exact chat opens.
8. **Permission.** Turn Accessibility off and ask Joey to type something. The bubble lists the four permissions; Show me how points at the switch. Turn it on and watch □ become ✓.
9. **Drawing.** In Safari ask "show me how to share this page". The eyes follow the pen and the wing says 1/N; point at Joey for Next and Back.
10. **Meeting.** Start Meeting Copilot, point at Joey, press What should I say?. The replies appear in the bubble.
11. **Offline.** Turn Wi-Fi off and ask something; the wing says offline. Turn it back on: Joey asks again by itself.
12. **Full screen.** Play a video full screen. Joey stays out of sight; holding the shortcut still works.
13. **Drop a file.** Drag a PDF onto the notch, let go, ask "summarise this".
14. **Menu.** The pulldown has Preview the Notch and Bring Pinned Notes Forward.

## After the rename to JoeyListens

The rename from Atticus was made and checked without a Mac: the Linux tests pass as before and `JoeyListens.swift`
passes `swiftc -typecheck` on macOS in GitHub Actions. These steps have not been run on a real Mac yet.

A. **Moving in.** On a Mac that had Atticus, run `./build.sh`. JoeyListens opens with your old settings, chats and routines, and the Atticus login item is gone (System Settings, General, Login Items).
B. **Permissions.** macOS ties permissions to the app, so JoeyListens asks again for Microphone, Accessibility, Screen Recording and Speech. Grant them in setup. The old Atticus rows can be removed.
C. **Name.** The menu bar says Ask Joey, the notch face says Joey, and "Hey Joey" wakes it when the wake word is on.
D. **Old app.** `~/Applications/Atticus.app` and `~/.config/atticus` are left in place; delete them once JoeyListens works.

Anything that looks off: note the step number and send a screenshot.
