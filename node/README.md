# Acoustic Index API — Node.js example

Zero-dependency Node.js client that walks the complete happy path of the Acoustic Index Read API in under 150 lines. No SDK, no `package.json`, no build step — just the built-in `fetch`.

Demonstrates:

1. **Search** for materials matching a query.
2. **Load the full detail** of the first result (description, images, specs, octave-band absorption).
3. **Conditional re-fetch** with `If-None-Match` and show that the server returns `304 Not Modified` when nothing has changed.
4. Print the rate-limit headers and `X-Request-Id` on every request so you can see how the quota behaves in real time.

## Prerequisites

- Node.js 18 or newer (needs the built-in global `fetch`).
- An Acoustic Index API key. Get one at <https://acousticindex.com/api/access> after signing in.

## Run it

```bash
# 1. Export your API key
export ACOUSTIC_INDEX_API_KEY="msk_live_..."

# 2. Run — the first argument is the search query (defaults to "holz")
node index.mjs holz
```

Optional env var: `ACOUSTIC_INDEX_BASE_URL` if you want to point at a staging host. Defaults to production.

## What you'll see

```
→ GET /materials/search?q=holz&limit=5
  200 OK in 180 ms
  rate-limit: 59/60 per window, resets in 58s
  x-request-id: 937d7c9d-b336-466d-9fe4-6143401b18dc
  total matches: 252 (has_more: true)

  1. wood — PTB – Physikalisch-Technische Bundesanstalt (α_w = 0.14)
  2. Holz-Akustikplatten mit Akustikvlies / 5 cm Hohlraum — PTB – ... (α_w = 0.57)
  3. Deckensegel aus Holz-Akustikplatten — PTB – ... (α_w = 0.43)
  ...

→ GET /materials/c5215438-6b1a-44b3-b784-4a468bc367d8
  200 OK in 120 ms
  ETag: W/"e8166539d97edf032c5fe1dddd8fd737"
  octave bands: {"125":0.14,"250":0.15,"500":0.15,"1000":0.14,"2000":0.14,"4000":0.14}

→ GET /materials/c5215438-6b1a-44b3-b784-4a468bc367d8  (with If-None-Match)
  304 Not Modified in 40 ms
  ✓ ETag cache hit — server skipped sending the body
```

## Using this in your own project

The only reusable piece is the `apiFetch` helper near the top of `index.mjs`. Copy it into your own code:

```js
async function apiFetch(path, init = {}) {
  const response = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers: {
      Authorization: `Bearer ${API_KEY}`,
      ...(init.headers ?? {}),
    },
  });

  if (!response.ok && response.status !== 304) {
    const body = await response.json().catch(() => ({ error: "unknown" }));
    throw new Error(`HTTP ${response.status} ${body.error}: ${body.message}`);
  }

  return response;
}
```

That's the entire integration. No SDK, no refresh tokens, no retries to build.

## License

MIT. Copy what you need.
