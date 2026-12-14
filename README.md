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

## The waitlist

Sign-ups go to `functions/api/waitlist.js`, a Cloudflare Pages Function, which keeps them in a free D1 database in the same Cloudflare account as the site. No other service or account is needed.

To switch it on, once the site is on Cloudflare Pages:

1. In the Cloudflare dashboard, open **Storage & databases > D1** and create a database called `joeylistens-waitlist`.
2. In the Pages project, open **Settings > Bindings**, add a **D1 database** binding with the variable name `WAITLIST`, and pick that database.
3. Redeploy (Deployments > the latest one > Retry deployment).

The table is made by itself on the first sign-up. To see the list, open the database's **Console** and run `SELECT * FROM waitlist ORDER BY joined_at;`.

How it behaves:

- A new email gets "You're on the list". The same email again gets "You're already on the list" and is stored once (emails are kept in lower case).
- A bad email, a bot filling the hidden field, or a post from another site is turned away.
- Until the database is bound, and anywhere without the function (opening `index.html` directly, `python3 -m http.server`), visitors are told the waitlist opens soon.
- Nothing else about the visitor is stored: just the email and the time.

To use a form service instead (Formspree, Basin and the like), put its URL in `data-endpoint` on `<form id="join">` in `index.html`. The page sends `{"email": "..."}` as JSON and understands their success and error replies. An empty `data-endpoint` shows "opens soon".

## Publishing

On Cloudflare Pages: connect this repository, set the production branch to `website`, leave the build command empty and set the output folder to `/`. The `functions` folder is picked up by itself.

It also runs on any static host, without the waitlist function. For GitHub Pages, set Pages to deploy from this `website` branch, root folder. Pages on a private repository needs a paid GitHub plan; on the free plan the repository has to be public.

## Ideas borrowed

- Pinning one picture while the scroll moves it through beats, and treating reduced motion as the same page standing still (cinematic scroll write-ups).
- Never hijacking the scroll: native scrolling with gentle smoothing, after the well-known criticism of the AirPods Pro page.
- Small 1-bit delights, like eyes that blink and look where you scroll (Playdate's playful details).

## Credits

- JoeyListens is built on Atticus (MIT).
- VT323 by Peter Hull, SIL Open Font License (`licenses/VT323-OFL.txt`).
- Lenis smooth scroll, MIT (`licenses/lenis-MIT.txt`).
