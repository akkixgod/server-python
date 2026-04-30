from Logic.Player import Players
from Packets.Messages.Server.Gameroom.TeamStreamMessage import TeamStream
from Utils.Reader import BSMessageReader


class TeamDudkaChat(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.message = self.read_string()

    def process(self):
        if self.player.room_id not in Players.RoomsDict:
            return
        TeamStream(self.client, self.player, self.message).sendToAllInRoom(self.player.room_id)
