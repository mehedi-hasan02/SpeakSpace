from dataclasses import dataclass
from datetime import timedelta

from livekit import api

from app.core.config import Settings

MICROPHONE_SOURCE = "microphone"


@dataclass(frozen=True)
class JoinToken:
    token: str
    url: str
    room_name: str
    identity: str
    expires_in: int


def create_join_token(
    settings: Settings, room_name: str, identity: str, display_name: str
) -> JoinToken:
    ttl = timedelta(minutes=settings.LIVEKIT_JOIN_TOKEN_MINUTES)
    grants = api.VideoGrants(
        room_join=True,
        room=room_name,
        can_publish=True,
        can_subscribe=True,
        can_publish_data=False,
        can_publish_sources=[MICROPHONE_SOURCE],
        can_update_own_metadata=False,
    )
    token = (
        api.AccessToken(
            settings.LIVEKIT_API_KEY, settings.LIVEKIT_API_SECRET.get_secret_value()
        )
        .with_identity(identity)
        .with_name(display_name)
        .with_grants(grants)
        .with_ttl(ttl)
        .to_jwt()
    )
    return JoinToken(
        token=token,
        url=settings.LIVEKIT_PUBLIC_URL,
        room_name=room_name,
        identity=identity,
        expires_in=int(ttl.total_seconds()),
    )
