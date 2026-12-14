# JoeyListens website

The one-page landing site for JoeyListens, in the One-Bit Desktop look: black, white and one grey, VT323 pixel type, square windows and hard shadows. It is plain HTML, CSS and JavaScript with no build step.

## Run it

Open `index.html`, or serve the folder:

```
python3 -m http.server 8000
```

## What's on the page

One long page that rides like a train. Each section is a station, and the rail on the right shows where you are.

1. **Hero:** Joey's eyes wake up in the notch, the headline types itself in.
2. **The notch:** scrolling scrubs Joey through rest, peek, listen, think, work and done while it tiles Spotify and Chrome.
3. **Just ask:** a train of ten real asks from the README, pulled sideways by your scroll.
4. **Circle it:** a lasso draws around a dithered photo, then Joey answers.
5. **Draw on screen:** the Pythagorean theorem sketched one stroke at a time.
6. **Learns:** first run versus every run after.
7. **Everything else:** eight feature tiles.
8. **Safe by default:** a confirm card you can actually press.
9. **Waitlist:** the train pulls into the station.

With "reduce motion" turned on, the same page shows with every scene finished and nothing moving.

## Opening the waitlist

The form is ready but not connected, because a static page has no server. To collect emails:

1. Pick a form service that accepts a JSON POST (for example Formspree, Basin or your own endpoint).
2. Put its URL in `data-endpoint` on `<form id="join">` in `index.html`.

The page sends `{"email": "..."}`, has a hidden honeypot field for bots, and shows a thank-you line on success. Until an endpoint is set, it tells visitors the waitlist opens soon.

## Publishing

It runs on any static host. For GitHub Pages, set Pages to deploy from this `website` branch, root folder. Pages on a private repository needs a paid GitHub plan; on the free plan the repository has to be public.

## Ideas borrowed

- Pinning one picture while the scroll moves it through beats, and treating reduced motion as the same page standing still (cinematic scroll write-ups).
- Never hijacking the scroll: native scrolling with gentle smoothing, after the well-known criticism of the AirPods Pro page.
- Small 1-bit delights, like eyes that blink and look where you scroll (Playdate's playful details).

## Credits

- JoeyListens is built on Atticus (MIT).
- VT323 by Peter Hull, SIL Open Font License (`licenses/VT323-OFL.txt`).
- Lenis smooth scroll, MIT (`licenses/lenis-MIT.txt`).
