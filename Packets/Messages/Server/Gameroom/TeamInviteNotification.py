from Utils.Writer import Writer
from Logic.Player import Players


class TeamInviteNotification(Writer):
    """Server → Client: You received a team invite (packet 24127)"""

    def __init__(self, client, player, room_id):
        super().__init__(client)
        self.id = 24127
        self.player = player
        self.room_id = room_id

    def encode(self):
        room = Players.RoomsDict.get(self.room_id, {})

        # Who is inviting
        self.writeInt(0)
        self.writeInt(self.player.low_id)           # inviter Low ID
        self.writeString(self.player.name)          # inviter name
        self.writeVint(28000000 + self.player.profile_icon)

        # Room to join
        self.writeInt(0)
        self.writeInt(self.room_id)                 # room Low ID

        # Map
        self.writeScId(15, room.get("mapID", 7))
