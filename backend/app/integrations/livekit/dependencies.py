from typing import Annotated

from fastapi import Depends

from app.core.config import get_settings
from app.integrations.livekit.base import RoomGateway
from app.integrations.livekit.client import LiveKitRoomGateway


def get_room_gateway() -> RoomGateway:
    return LiveKitRoomGateway(get_settings())


RoomGatewayDep = Annotated[RoomGateway, Depends(get_room_gateway)]
