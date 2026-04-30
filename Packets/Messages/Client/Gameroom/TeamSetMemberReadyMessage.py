from Logic.Player import Players
from Packets.Messages.Server.Gameroom.TeamGameroomDataMessage import TeamGameroomDataMessage
from Packets.Messages.Server.Gameroom.TeamGameStartingMessage import TeamGameStartingMessage

from Utils.Reader import BSMessageReader


class TeamSetMemberReadyMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        pass

    def process(self):
        self.player.isReady = 1 if self.player.isReady == 0 else 0

        if self.player.room_id in Players.RoomsDict:
            member_data = Players.RoomsDict[self.player.room_id]["members_data"]
            if self.player.low_id in member_data:
                member_data[self.player.low_id]["isReady"] = self.player.isReady
                member_data[self.player.low_id]["state"] = 1 if self.player.isReady else 3

        TeamGameroomDataMessage(self.client, self.player).sendToAllInRoom(self.player.room_id)

        if self.player.isReady == 1:
            TeamGameStartingMessage(self.client, self.player).send()
