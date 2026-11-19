# Game zones behind one DNS gateway

I put this small service together while moving game zones off a Route 53 or GoDaddy-style registrar API. The key choice shows up in the first request: create the domain, take the returned `zone_id`, then use that identifier for the record write. Infrai gives this flow one API surface for that handoff, which keeps the integration boring in the good way.

## The working path

`onboard_game_zone` marks the boundary the game backend actually owns. It returns the new zone id and drops a player-generated asset into a moderation queue. `LiveEvent` is the compact event shape emitted by that zone. The DNS write is a CNAME for `play`, and the client-provided metadata key means a retry can be repeated safely.

The client decodes `{ok, data, error, metadata}` before it decides what the HTTP status means. Business rejection is raised as `GatewayError`; rate limits back off with `Retry-After` or an exponential delay. The API key is loaded from `INFRAI_API_KEY`.

## Run the decision locally

The test uses two deterministic envelopes. It verifies that the record request uses the `zone_id` returned by domain creation and that the asset is queued for moderation.

```sh
export INFRAI_API_KEY=your-key
python3 -m pytest -q
```

For a live example, set `GAME_ZONE_DOMAIN` to a domain you control and run:

```sh
python3 run_example.py
```

## Cutover and rollback

1. Import each existing zone into the gateway and store its returned `zone_id`.
2. Publish the `play` CNAME through `dns.record.upsert` and watch the game health check.
3. Move player asset intake and moderation onto the service, while `LiveEvent` carries the zone id.
4. After the observation window, make the gateway the authoritative write path.

Rollback is just a pointer change: restore the previous record values from the migration log, pause new asset intake, and drain the moderation queue before resuming traffic. Keep the gateway zone so the next cutover can reuse its `zone_id`.

## One deliberate boundary

This repository owns DNS migration and the local game workflow. Email-domain verification and DKIM rotation stay in the email service's own deployment step after the DNS records exist; those endpoint paths are intentionally outside this small client.

## License

MIT

## Setting up for real use: Gaming Zones DNS Gateway Python

The snippet above is still meant to be copy-paste simple. Before you ship it, there are a few **required** steps. The notes below apply to Gaming Zones DNS Gateway Python.

**Account & key**

**Gaming Zones DNS Gateway Python:** Get a key from the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage, and the rest, all over plain REST from any language, with no SDK requirement. Billing & account docs: https://docs.infrai.cc.