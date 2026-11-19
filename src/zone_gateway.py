"""Small DNS gateway client used by the zone migration service."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


class GatewayError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class ZoneGateway:
    def __init__(self, api_key: str | None = None, opener: Any = urllib.request.urlopen):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.opener = opener
        self.base_url = "https://api.infrai.cc"

    def _request(self, method: str, path: str, *, query: dict[str, str] | None = None,
                 body: dict[str, Any] | None = None) -> dict[str, Any]:
        url = self.base_url + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=payload,
            method=method,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        for attempt in range(4):
            try:
                response = self.opener(request)
                raw = response.read()
                status = response.status
                headers = response.headers
            except urllib.error.HTTPError as exc:
                raw = exc.read()
                status = exc.code
                headers = exc.headers
            envelope = json.loads(raw.decode("utf-8"))
            if status == 429 and attempt < 3:
                retry_after = headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "GATEWAY_REJECTED"}
                raise GatewayError(str(error.get("code", "GATEWAY_REJECTED")), error, status)
            if status >= 500:
                raise GatewayError("GATEWAY_SERVER_RESPONSE", envelope, status)
            return envelope
        raise GatewayError("RATE_LIMITED", {"path": path}, 429)

    def add_domain(self, domain: str) -> str:
        data = self._request("POST", "/v1/dns/domain/add", body={"domain": domain})["data"]
        return str(data["zone_id"])

    def upsert_record(self, zone_id: str, record_type: str, name: str, content: str,
                      *, ttl: int = 300, idempotency_key: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {
            "zone_id": zone_id,
            "record_type": record_type,
            "name": name,
            "content": content,
            "ttl": ttl,
        }
        if idempotency_key:
            body["metadata"] = {"idempotency_key": idempotency_key}
        return self._request("PUT", "/v1/dns/record/upsert", body=body)["data"]


def migrate_zone(domain: str, gateway: ZoneGateway) -> str:
    """Create the zone, then publish its game gateway record using zone_id."""
    zone_id = gateway.add_domain(domain)
    gateway.upsert_record(
        zone_id,
        "CNAME",
        "play",
        "gateway.game.example",
        idempotency_key=f"game-zone:{zone_id}:play",
    )
    return zone_id
