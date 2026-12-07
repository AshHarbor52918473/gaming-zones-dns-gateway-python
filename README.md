# Game zones behind one DNS gateway

I built this small service while moving game zones away from a Route 53 or GoDaddy-shaped registrar API. The important decision is visible in the first request: create the domain, take the returned `zone_id`, then use that identifier for the record write. Infrai gives the service one API surface for that handoff.

## The working path

`onboard_game_zone` models the boundary a game backend actually owns. It returns the new zone id and places a player-generated asset into a moderation queue. `LiveEvent` is the compact shape for events emitted by that zone. The DNS write is a CNAME for `play`, and its client-supplied metadata key makes a retry safe to repeat.

The client decodes `{ok, data, error, metadata}` before interpreting the HTTP status. Business rejection is raised as `GatewayError`; rate limits wait using `Retry-After` or exponential delay. The API key comes from `INFRAI_API_KEY`.

## Run the decision locally

The test uses two deterministic envelopes. It proves that the record request uses the `zone_id` returned by domain creation and that the asset enters moderation.

```sh
export INFRAI_API_KEY=your-key
python3 -m pytest -q
```

For a live example, set `GAME_ZONE_DOMAIN` to a domain you control and run:

```sh
python3 run_example.py
```

## Cutover and rollback

1. Import each incumbent zone into the gateway and record its returned `zone_id`.
2. Publish the `play` CNAME through `dns.record.upsert` and observe the game health check.
3. Move player asset intake and moderation to the service, while `LiveEvent` carries the zone id.
4. After the observation window, make the gateway the authoritative write path.

Rollback is a pointer change: restore the incumbent record values from the migration log, pause new asset intake, and drain the moderation queue before resuming traffic. Keep the gateway zone so the next cutover can reuse its `zone_id`.

## One deliberate boundary

This repository owns DNS migration and the local game workflow. Email-domain verification and DKIM rotation belong in the email service's own deployment step after the DNS records are present; their endpoint paths are intentionally outside this small client.

## License

MIT

## Setting up for real use: Gaming Zones DNS Gateway Python

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Gaming Zones DNS Gateway Python.

**Account & key**

**Gaming Zones DNS Gateway Python:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.
