import logging

import aiohttp
from livekit import api

from app.core.config import Settings
from app.core.exceptions.errors import UpstreamError

logger = logging.getLogger(__name__)

EMPTY_ROOM_TIMEOUT_SECONDS = 300
DEPARTURE_TIMEOUT_SECONDS = 20
UNAVAILABLE_ERRORS = (api.TwirpError, aiohttp.ClientError, TimeoutError)


def voice_server_unavailable(
    action: str, room_name: str, exc: Exception
) -> UpstreamError:
    logger.warning("Could not %s LiveKit room %s: %s", action, room_name, exc)
    return UpstreamError("The voice server is not available.")


class LiveKitRoomGateway:
    def __init__(self, settings: Settings) -> None:
        self.url = settings.LIVEKIT_URL
        self.api_key = settings.LIVEKIT_API_KEY
        self.api_secret = settings.LIVEKIT_API_SECRET.get_secret_value()
        self.agent_name = settings.LIVEKIT_AGENT_NAME

    def _client(self) -> api.LiveKitAPI:
        return api.LiveKitAPI(self.url, self.api_key, self.api_secret)

    async def create_room(self, room_name: str, agent_metadata: str) -> None:
        request = api.CreateRoomRequest(
            name=room_name,
            empty_timeout=EMPTY_ROOM_TIMEOUT_SECONDS,
            departure_timeout=DEPARTURE_TIMEOUT_SECONDS,
            agents=[
                api.RoomAgentDispatch(
                    agent_name=self.agent_name, metadata=agent_metadata
                )
            ],
        )
        try:
            async with self._client() as client:
                await client.room.create_room(request)
        except UNAVAILABLE_ERRORS as exc:
            raise voice_server_unavailable("create", room_name, exc) from exc

    async def delete_room(self, room_name: str) -> None:
        try:
            async with self._client() as client:
                await client.room.delete_room(api.DeleteRoomRequest(room=room_name))
        except api.TwirpError as exc:
            if exc.code != api.TwirpErrorCode.NOT_FOUND:
                raise voice_server_unavailable("delete", room_name, exc) from exc
        except UNAVAILABLE_ERRORS as exc:
            raise voice_server_unavailable("delete", room_name, exc) from exc
