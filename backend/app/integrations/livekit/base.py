from typing import Protocol


class RoomGateway(Protocol):
    async def create_room(self, room_name: str, agent_metadata: str) -> None: ...

    async def delete_room(self, room_name: str) -> None: ...
