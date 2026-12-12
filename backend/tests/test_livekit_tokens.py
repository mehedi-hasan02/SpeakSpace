import jwt

from app.core.config import get_settings
from app.integrations.livekit.tokens import create_join_token


def decode(token: str) -> dict[str, object]:
    settings = get_settings()
    claims: dict[str, object] = jwt.decode(
        token,
        settings.LIVEKIT_API_SECRET.get_secret_value(),
        algorithms=["HS256"],
    )
    return claims


def test_join_token_only_allows_joining_its_room_with_a_microphone() -> None:
    join = create_join_token(get_settings(), "session-abc", "user-1", "Rahim")

    claims = decode(join.token)
    video = claims["video"]

    assert claims["sub"] == "user-1"
    assert claims["name"] == "Rahim"
    assert video == {
        "roomJoin": True,
        "room": "session-abc",
        "canPublish": True,
        "canSubscribe": True,
        "canPublishData": False,
        "canPublishSources": ["microphone"],
        "canUpdateOwnMetadata": False,
    }


def test_join_token_is_short_lived_and_points_to_the_public_url() -> None:
    settings = get_settings()

    join = create_join_token(settings, "session-abc", "user-1", "Rahim")
    claims = decode(join.token)

    assert join.url == settings.LIVEKIT_PUBLIC_URL
    assert join.expires_in == settings.LIVEKIT_JOIN_TOKEN_MINUTES * 60
    assert isinstance(claims["exp"], int)
    assert isinstance(claims["nbf"], int)
    assert claims["exp"] - claims["nbf"] == join.expires_in
