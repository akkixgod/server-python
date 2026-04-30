from Logic.Player import Players
from Packets.Messages.Server.Gameroom.TeamGameroomDataMessage import TeamGameroomDataMessage

from Utils.Reader import BSMessageReader


class TeamSetLocationMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.player.csv_id = self.read_Vint()
        self.player.map_id = self.read_Vint()

    def process(self):
        if self.player.room_id in Players.RoomsDict:
            room = Players.RoomsDict[self.player.room_id]
            room["mapID"] = self.player.map_id
            room["csv_id"] = self.player.csv_id
        TeamGameroomDataMessage(self.client, self.player).sendToAllInRoom(self.player.room_id)
