from Logic.Player import Players
from Packets.Messages.Server.Gameroom.TeamLeftMessage import TeamLeftMessage
from Packets.Messages.Server.Gameroom.TeamGameroomDataMessage import TeamGameroomDataMessage

from Utils.Reader import BSMessageReader


class TeamLeaveMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        pass

    def process(self):
        room_id = self.player.room_id

        # Tell this player they left
        TeamLeftMessage(self.client, self.player).send()

        room = Players.RoomsDict.get(room_id)
        if not room:
            self.player.room_id = 0
            return

        # Remove from room
        if self.player.low_id in room["members"]:
            room["members"].remove(self.player.low_id)
        room["members_data"].pop(self.player.low_id, None)
        self.player.room_id = 0

        if not room["members"]:
            # Last member left — dissolve room
            del Players.RoomsDict[room_id]
        else:
            # Transfer ownership if needed
            if room["owner"] == self.player.low_id:
                room["owner"] = room["members"][0]
            # Notify remaining members
            TeamGameroomDataMessage(self.client, self.player, room_id).sendToAllInRoom(room_id)
