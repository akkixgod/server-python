from Utils.Writer import Writer


class TeamStream(Writer):
    def __init__(self, client, player, message=""):
        super().__init__(client)
        self.player = player
        self.id = 24131
        self.message = message

    def encode(self):
        self.writeVint(0)                           # Room High ID
        self.writeVint(self.player.room_id)         # Room Low ID
        self.writeVint(1)
        self.writeVint(2)                           # Event type (2 = chat)
        self.writeVint(0)
        self.writeVint(1)                           # Tick
        self.writeVint(0)                           # Sender High ID
        self.writeVint(self.player.low_id)          # Sender Low ID
        self.writeString(self.player.name)          # Sender name
        self.writeVint(0)
        self.writeVint(0)                           # Age (seconds)
        self.writeVint(0)
        self.writeString(self.message)              # Message text
