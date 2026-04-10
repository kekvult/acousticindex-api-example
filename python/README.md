# Acoustic Index API — Python example

Zero-dependency Python example for the Acoustic Index Read API. Uses only the standard library (`urllib.request`), so you can run it on any stock Python 3.8+ install without `pip install`.

Demonstrates:

1. **Search** for materials matching a query.
2. **Load the full detail** of the first result (description, images, specs, octave-band absorption).
3. **Conditional re-fetch** with `If-None-Match` and confirm the server returns `304 Not Modified` when nothing has changed.
4. Print the rate-limit headers and `X-Request-Id` on every request.

## Prerequisites

- Python 3.8 or newer.
- An Acoustic Index API key. Get one at <https://acousticindex.com/api/access> after signing in.

## Run it

```bash
# 1. Export your API key
export ACOUSTIC_INDEX_API_KEY="msk_live_..."

# 2. Run — the first argument is the search query (defaults to "holz")
python main.py holz
```

Optional env var: `ACOUSTIC_INDEX_BASE_URL` if you want to point at a staging host. Defaults to production.

## Prefer `requests`?

The standard library is intentional: the example runs anywhere without setup. If you already use `requests` in your project, the port is four lines:

```python
import requests

def api_fetch(path, headers=None):
    response = requests.get(
        f"{BASE_URL}{path}",
        headers={"Authorization": f"Bearer {API_KEY}", **(headers or {})},
    )
    return response
```

That `Authorization: Bearer <key>` is the entire auth flow. No handshakes, no signing, no refresh tokens.

## License

MIT. Copy what you need.
