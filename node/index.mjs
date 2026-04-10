#!/usr/bin/env node
/**
 * Acoustic Index Read API — minimal Node.js example.
 *
 * Demonstrates the complete happy path:
 *   1. Search for materials
 *   2. Load the detail for the first result
 *   3. Re-fetch the same detail with If-None-Match and confirm the 304
 *
 * Usage:
 *   ACOUSTIC_INDEX_API_KEY=msk_live_... node index.mjs [query]
 *
 * The first CLI argument is the search query (defaults to "holz").
 * Optional: ACOUSTIC_INDEX_BASE_URL to point at a non-production host.
 *
 * No dependencies. Uses only built-in fetch (Node 18+).
 */

const API_KEY = process.env.ACOUSTIC_INDEX_API_KEY;
const BASE_URL = process.env.ACOUSTIC_INDEX_BASE_URL || "https://acousticindex.com/api/v1";

if (!API_KEY) {
    console.error("ERROR: set ACOUSTIC_INDEX_API_KEY in your environment.");
    console.error("       Get one at https://acousticindex.com/api/access");
    process.exit(1);
}

const query = process.argv[2] ?? "holz";

/**
 * Wraps fetch with the Authorization header and logs timing + rate-limit
 * headers. Throws on non-2xx / non-304 responses with the structured
 * { error, message } body the API returns.
 */
async function apiFetch(path, init = {}) {
    const url = `${BASE_URL}${path}`;
    const started = Date.now();
    const response = await fetch(url, {
        ...init,
        headers: {
            Authorization: `Bearer ${API_KEY}`,
            ...(init.headers ?? {}),
        },
    });
    const elapsed = Date.now() - started;

    const remaining = response.headers.get("ratelimit-remaining");
    const limit = response.headers.get("ratelimit-limit");
    const reset = response.headers.get("ratelimit-reset");
    const requestId = response.headers.get("x-request-id");

    console.log(`  ${response.status} ${response.statusText} in ${elapsed} ms`);
    if (limit) {
        console.log(`  rate-limit: ${remaining}/${limit} per window, resets in ${reset}s`);
    }
    if (requestId) {
        console.log(`  x-request-id: ${requestId}`);
    }

    if (response.status === 304) {
        return { status: 304, headers: response.headers, body: null };
    }

    const body = await response.json().catch(() => ({ error: "invalid_json", message: "Response was not JSON" }));

    if (!response.ok) {
        const err = new Error(`HTTP ${response.status} ${body.error}: ${body.message}`);
        err.status = response.status;
        err.body = body;
        throw err;
    }

    return { status: response.status, headers: response.headers, body };
}

function formatAlphaW(value) {
    return value == null ? "n/a" : value.toFixed(2);
}

async function main() {
    // --- Step 1: search ----------------------------------------------------
    console.log(`\n→ GET /materials/search?q=${encodeURIComponent(query)}&limit=5`);
    const search = await apiFetch(`/materials/search?q=${encodeURIComponent(query)}&limit=5`);
    console.log(`  total matches: ${search.body.total_count} (has_more: ${search.body.has_more})\n`);

    search.body.items.forEach((item, index) => {
        console.log(
            `  ${index + 1}. ${item.label} — ${item.manufacturer} (α_w = ${formatAlphaW(item.alpha_w)})`,
        );
    });

    if (search.body.items.length === 0) {
        console.log("\nNo results, nothing to do.");
        return;
    }

    // --- Step 2: first detail ---------------------------------------------
    const firstId = search.body.items[0].id;
    console.log(`\n→ GET /materials/${firstId}`);
    const detail = await apiFetch(`/materials/${firstId}`);
    const etag = detail.headers.get("etag");
    if (etag) {
        console.log(`  ETag: ${etag}`);
    }

    const variant = detail.body.variants?.[0];
    if (variant?.alpha_s_octave) {
        console.log(`  octave bands: ${JSON.stringify(variant.alpha_s_octave)}`);
    } else {
        console.log(`  (no measured variants yet)`);
    }

    // --- Step 3: conditional re-fetch with If-None-Match ------------------
    if (etag) {
        console.log(`\n→ GET /materials/${firstId}  (with If-None-Match)`);
        const cached = await apiFetch(`/materials/${firstId}`, {
            headers: { "If-None-Match": etag },
        });
        if (cached.status === 304) {
            console.log("  ✓ ETag cache hit — server skipped sending the body");
        } else {
            console.log(`  server did not return 304 (status ${cached.status})`);
        }
    }

    console.log("\nDone.");
}

main().catch((err) => {
    console.error("\nRequest failed:", err.message);
    if (err.body) {
        console.error("Response body:", err.body);
    }
    process.exit(1);
});
