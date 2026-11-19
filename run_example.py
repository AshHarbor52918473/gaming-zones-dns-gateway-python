import os

from src.gaming_zones import PlayerAsset, onboard_game_zone
from src.zone_gateway import ZoneGateway


def main() -> None:
    domain = os.environ.get("GAME_ZONE_DOMAIN", "play.example.com")
    asset = PlayerAsset("demo-asset", "demo-player", "starter-skin")
    zone_id, queue = onboard_game_zone(domain, ZoneGateway(), asset)
    print({"zone_id": zone_id, "moderation_queue": queue.pending_asset_ids})


if __name__ == "__main__":
    main()
