from gaming_zones import PlayerAsset, onboard_game_zone
from zone_gateway import ZoneGateway


class FakeResponse:
    status = 200
    headers = {}

    def __init__(self, payload):
        self.payload = payload

    def read(self):
        import json
        return json.dumps(self.payload).encode("utf-8")


def test_onboarding_uses_returned_zone_id_and_queues_asset():
    calls = []

    def opener(request):
        import json
        calls.append((request.method, request.full_url, json.loads(request.data) if request.data else None))
        if request.full_url.endswith("/domain/add"):
            return FakeResponse({"ok": True, "data": {"zone_id": "zone-7"}, "error": None, "metadata": {}})
        return FakeResponse({"ok": True, "data": {"record_id": "record-3"}, "error": None, "metadata": {}})

    gateway = ZoneGateway(api_key="test-key", opener=opener)
    zone_id, queue = onboard_game_zone(
        "play.example.com", gateway, PlayerAsset("asset-1", "player-4", "skin-data")
    )

    assert zone_id == "zone-7"
    assert queue.pending_asset_ids == ["asset-1"]
    assert calls[0][0:2] == ("POST", "https://api.infrai.cc/v1/dns/domain/add")
    assert calls[1][0:2] == ("PUT", "https://api.infrai.cc/v1/dns/record/upsert")
    assert calls[1][2]["zone_id"] == "zone-7"
