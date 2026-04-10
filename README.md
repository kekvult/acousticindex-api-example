# Acoustic Index API — examples

Minimal, copy-paste friendly example clients for the [Acoustic Index Read API](https://acousticindex.com/api).

The Read API lets you search our library of acoustic materials and load the full product details, including ISO 354 absorption coefficients broken down by frequency band. Use it to bring acoustic data into your own planning tools, simulations, plugins, or apps.

- **Docs:** <https://acousticindex.com/api>
- **Base URL:** `https://acousticindex.com/api/v1`
- **Auth:** one API key, sent in the `Authorization` header on every request

## Getting an API key

1. Sign in at <https://acousticindex.com/api/access>.
2. Fill out the short "Request beta access" form (use case, app name, expected request volume).
3. Once your account is approved, create an API key right on the same page. You can create more keys later if you want separate ones for dev, staging, or production, but they all share the same daily rate limit (see below). You see each key's full secret once, so copy it straight into your password manager or `.env` file.

That's the entire onboarding. You don't need a new key per install, per machine, or per reboot — the same key works on every environment you paste it into, until you revoke it or it expires.

## Examples

| Language | Folder | What it shows |
|---|---|---|
| Node.js | [`node/`](./node) | Dependency-free Node script: search, load detail, conditional re-fetch with `If-None-Match`, rate-limit headers |
| Python | [`python/`](./python) | Same flow in pure standard-library Python (no `pip install` needed) |

More language bindings will land here over time (Blender add-on, etc.). PRs welcome.

## The shape of every API call

Regardless of language:

```http
GET /api/v1/materials/search?q=holz&limit=5 HTTP/1.1
Host: acousticindex.com
Authorization: Bearer YOUR_API_KEY
```

The `Bearer` in front is just the HTTP prefix for API keys in the `Authorization` header, as defined by RFC 6750. Your actual API key is everything after it.

Every response carries:

- `X-Request-Id` — unique UUID for this call. Include it in any bug report and we can find it in our logs in seconds.
- `RateLimit-Limit` / `RateLimit-Remaining` / `RateLimit-Reset` — your current quota. Default is 60 requests per minute and 1,000 per day, **shared across every API key on your account**. Creating more keys does not raise the cap — they all draw from the same daily pool.
- `ETag` on detail responses — send it back as `If-None-Match` on the next call to get a `304 Not Modified` when nothing has changed.

Error responses always follow the same shape:

```json
{ "error": "invalid_token", "message": "API key is missing or invalid." }
```

Branch on `error` in your code, show `message` in logs.

## License

MIT. See [`LICENSE`](./LICENSE). Copy anything from these examples into your own code without attribution.
