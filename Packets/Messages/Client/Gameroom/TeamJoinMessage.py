from Logic.Player import Players
from Packets.Messages.Server.Gameroom.TeamGameroomDataMessage import TeamGameroomDataMessage
from Packets.Messages.Server.Gameroom.TeamLeftMessage import TeamLeftMessage

from Utils.Reader import BSMessageReader


class TeamJoinMessage(BSMessageReader):
    """Client → Server: Accept invite / join room by ID (packet 14352)"""

    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.room_high_id = self.read_int()
        self.room_low_id  = self.read_int()

    def process(self):
        room_id = self.room_low_id
        room = Players.RoomsDict.get(room_id)

        if not room:
            return

        if self.player.low_id in room["members"]:
            # Already in — just send current state
            TeamGameroomDataMessage(self.client, self.player, room_id).send()
            return

        if len(room["members"]) >= 3:
            return

        # Leave previous room if in one
        old_room_id = self.player.room_id
        if old_room_id and old_room_id != room_id and old_room_id in Players.RoomsDict:
            old_room = Players.RoomsDict[old_room_id]
            if self.player.low_id in old_room["members"]:
                old_room["members"].remove(self.player.low_id)
                old_room["members_data"].pop(self.player.low_id, None)
            if not old_room["members"]:
                del Players.RoomsDict[old_room_id]
            elif old_room["owner"] == self.player.low_id:
                old_room["owner"] = old_room["members"][0]

        # Join new room
        room["members"].append(self.player.low_id)
        room["members_data"][self.player.low_id] = {
            "brawler_id": self.player.brawler_id,
            "isReady": 0,
            "team": 0,
            "state": 3,
        }
        self.player.room_id = room_id

        # Notify all members (including the new joiner)
        TeamGameroomDataMessage(self.client, self.player, room_id).sendToAllInRoom(room_id)
