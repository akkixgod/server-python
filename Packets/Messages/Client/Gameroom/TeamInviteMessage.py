from Logic.Player import Players
from Database.DatabaseManager import accounts
from Packets.Messages.Server.Gameroom.TeamInviteNotification import TeamInviteNotification

from Utils.Reader import BSMessageReader


class TeamInviteMessage(BSMessageReader):
    """Client → Server: Invite player to current room (packet 14356)"""

    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.target_high_id = self.read_int()
        self.target_low_id  = self.read_int()

    def process(self):
        room_id = self.player.room_id
        if room_id not in Players.RoomsDict:
            return

        room = Players.RoomsDict[room_id]
        if self.target_low_id in room["members"]:
            return

        if len(room["members"]) >= 3:
            return

        target = accounts.find_one({'lowID': self.target_low_id})
        if not target:
            return

        TeamInviteNotification(self.client, self.player, room_id).sendWithLowID(self.target_low_id)
