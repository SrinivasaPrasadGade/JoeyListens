// POST /api/waitlist
// Cloudflare Pages Function that adds one email to the waitlist.
// Sign-ups are kept in a D1 database bound to the Pages project as WAITLIST
// (Settings > Bindings > D1 database). The table is made on first use.
//
// Replies with JSON:
//   201 { ok: true,  status: "new" }       first time for this email
//   200 { ok: true,  status: "already" }   this email is already on the list
//   400 { ok: false, error: "invalid_email" | "bad_request" }
//   403 { ok: false, error: "forbidden" }  posted from another site
//   503 { ok: false, error: "not_ready" }  no database bound yet

const EMAIL = /^[^\s@]{1,64}@[^\s@]+\.[^\s@]{2,}$/;

const reply = (body, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
  });

const sameSite = request => {
  const origin = request.headers.get('Origin');
  if (!origin) return true;
  try { return new URL(origin).host === new URL(request.url).host; } catch (e) { return false; }
};

export async function onRequestPost({ request, env }) {
  if (!sameSite(request)) return reply({ ok: false, error: 'forbidden' }, 403);

  const db = env.WAITLIST;
  if (!db) return reply({ ok: false, error: 'not_ready' }, 503);

  let data;
  try {
    const type = request.headers.get('Content-Type') || '';
    data = type.includes('application/json') ? await request.json() : Object.fromEntries(await request.formData());
  } catch (e) {
    return reply({ ok: false, error: 'bad_request' }, 400);
  }
  if (!data || typeof data !== 'object') return reply({ ok: false, error: 'bad_request' }, 400);

  // The hidden "website" field is only ever filled by bots: say yes and keep nothing.
  if (data.website) return reply({ ok: true, status: 'new' }, 201);

  const email = String(data.email || '').trim().toLowerCase();
  if (email.length > 254 || !EMAIL.test(email)) return reply({ ok: false, error: 'invalid_email' }, 400);

  await db.prepare('CREATE TABLE IF NOT EXISTS waitlist (email TEXT PRIMARY KEY, joined_at TEXT NOT NULL)').run();
  const result = await db
    .prepare('INSERT INTO waitlist (email, joined_at) VALUES (?1, ?2) ON CONFLICT(email) DO NOTHING')
    .bind(email, new Date().toISOString())
    .run();

  return result.meta.changes
    ? reply({ ok: true, status: 'new' }, 201)
    : reply({ ok: true, status: 'already' });
}
