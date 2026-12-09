# Plan: add rate limiting to the public API

The input neon-build expects: an approved plan with an ordered task list.
Each task names its files, what to build, when it is done and, optionally, its
thinking level. Copy this shape.

## Context

The public API (`/api/*`) has no rate limiting. Add a token bucket, 60 requests
a minute per API key, that answers `429` with a `Retry-After` header when empty.
Redis-backed so it works across instances.

## Branch and PR

- Branch: `feat/api-rate-limit`
- PR target: `main`

## Guardrails

- Use the `ioredis` client already in the repo; add no new dependency.
- Keep the response shape of every existing `2xx` endpoint.
- Limiting stays on in production even when Redis is slow.

## Test commands (the gate)

- Unit: `npm test -- src/ratelimit src/middleware`
- Build: `npm run build`

## Tasks

### T1: token-bucket core

- **Files:** `src/ratelimit/bucket.ts`, `src/ratelimit/bucket.test.ts`
- **Thinking:** medium
- **Do:** a pure token bucket (capacity, refill rate, `tryConsume`). No Redis,
  no HTTP.
- **Done when:** tests cover refill over time, burst and exhaustion.

### T2: Redis-backed store

- **Files:** `src/ratelimit/store.ts`, `src/ratelimit/store.test.ts`
- **Depends on:** T1 (`Bucket`).
- **Do:** save and load bucket state in Redis keyed by API key, with the client
  from `src/redis.ts`.
- **Done when:** tests against an in-memory Redis cover the round trip and TTL
  expiry.

### T3: middleware and wiring

- **Files:** `src/middleware/rate-limit.ts`,
  `src/middleware/rate-limit.test.ts`, `src/server.ts`
- **Depends on:** T1, T2.
- **Thinking:** xhigh
- **Do:** Express middleware that takes a token per request, answers `429` with
  `Retry-After` when empty, mounted on `/api/*` in `src/server.ts`.
- **Done when:** tests cover pass-through under the limit and `429` over it;
  the build is green.
