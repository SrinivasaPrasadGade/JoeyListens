# JoeyListens website

The one-page landing site for JoeyListens, in the One-Bit Desktop look: black, white and one grey, VT323 pixel type, square windows and hard shadows. It is plain HTML, CSS and JavaScript with no build step, served by a small Cloudflare Worker that also runs the waitlist.

- `public/`: the site itself.
- `worker/`: the Worker. It serves `public/` and answers `POST /api/waitlist`.
- `wrangler.jsonc`: the Worker's settings, including the waitlist database.

## Run it

With the waitlist working (needs Node):

```
npx wrangler dev
```

Just the page:

```
cd public && python3 -m http.server 8000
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

Sign-ups go to `worker/waitlist.js`, which keeps them in a free D1 database called `joeylistens-waitlist` in the same Cloudflare account as the site. No other service or account is needed.

`wrangler.jsonc` binds that database as `WAITLIST` without an id, so the first deploy creates it and links it by itself. To use a database you made yourself instead, add its `"database_id"` to the `d1_databases` entry.

The table is made by itself on the first sign-up. To see the list, open **Storage & databases > D1**, pick the database, open **Console** and run `SELECT * FROM waitlist ORDER BY joined_at;`.

How it behaves:

- A new email gets "You're on the list". The same email again gets "You're already on the list" and is stored once (emails are kept in lower case).
- A bad email, a bot filling the hidden field, or a post from another site is turned away.
- Anywhere without the Worker (opening `public/index.html` directly, `python3 -m http.server`), visitors are told the waitlist opens soon.
- Nothing else about the visitor is stored: just the email and the time.

To use a form service instead (Formspree, Basin and the like), put its URL in `data-endpoint` on `<form id="join">` in `public/index.html`. The page sends `{"email": "..."}` as JSON and understands their success and error replies. An empty `data-endpoint` shows "opens soon".

## Publishing

On Cloudflare (free plan): **Workers & Pages > Create application > From Git repository**, pick this repository, keep the deploy command `npx wrangler deploy`, leave the build command empty, and set the branch to `website` (or after creating: **Settings > Build > Branch control**, production branch `website`). Every push to `website` deploys.

## Ideas borrowed

- Pinning one picture while the scroll moves it through beats, and treating reduced motion as the same page standing still (cinematic scroll write-ups).
- Never hijacking the scroll: native scrolling with gentle smoothing, after the well-known criticism of the AirPods Pro page.
- Small 1-bit delights, like eyes that blink and look where you scroll (Playdate's playful details).

## Credits

- JoeyListens is built on Atticus (MIT).
- VT323 by Peter Hull, SIL Open Font License (`licenses/VT323-OFL.txt`).
- Lenis smooth scroll, MIT (`licenses/lenis-MIT.txt`).
