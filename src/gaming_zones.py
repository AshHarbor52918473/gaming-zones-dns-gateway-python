"""Domain model for player assets, live events, and moderation queues."""

from dataclasses import dataclass, field
from typing import Any

from src.zone_gateway import ZoneGateway, migrate_zone


@dataclass
class PlayerAsset:
    asset_id: str
    owner_id: str
    content: str
    status: str = "pending_moderation"


@dataclass
class LiveEvent:
    event_id: str
    zone_id: str
    event_type: str
    payload: dict[str, Any]


@dataclass
class ModerationQueue:
    pending_asset_ids: list[str] = field(default_factory=list)

    def enqueue(self, asset: PlayerAsset) -> None:
        if asset.status == "pending_moderation" and asset.asset_id not in self.pending_asset_ids:
            self.pending_asset_ids.append(asset.asset_id)


def onboard_game_zone(domain: str, gateway: ZoneGateway, asset: PlayerAsset) -> tuple[str, ModerationQueue]:
    zone_id = migrate_zone(domain, gateway)
    queue = ModerationQueue()
    queue.enqueue(asset)
    return zone_id, queue
