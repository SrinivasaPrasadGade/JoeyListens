// The JoeyListens site as a Cloudflare Worker.
// Everything in public/ is served as static files. The Worker only runs for
// /api/* (see run_worker_first in wrangler.jsonc).

import { addToWaitlist } from './waitlist.js';

const json = (body, status) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
  });

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);

    if (pathname === '/api/waitlist') {
      if (request.method !== 'POST') {
        return new Response(JSON.stringify({ ok: false, error: 'method_not_allowed' }), {
          status: 405,
          headers: { 'Content-Type': 'application/json', Allow: 'POST' },
        });
      }
      try {
        return await addToWaitlist(request, env);
      } catch (e) {
        console.error('waitlist error', e);
        return json({ ok: false, error: 'server_error' }, 500);
      }
    }

    if (pathname.startsWith('/api/')) return json({ ok: false, error: 'not_found' }, 404);

    return env.ASSETS.fetch(request);
  },
};
