from Utils.Writer import Writer
from Database.DatabaseManager import DataBase


class FriendListUpdateMessage(Writer):

    def __init__(self, client, player, friendLowID):
        super().__init__(client)
        self.id = 20106
        self.player = player
        self.friendID = friendLowID

    def encode(self):
        if not DataBase.getFriendData(self, self.friendID):
            return
        self.writeVint(1)
        self.writeInt(0)                        # HighID
        self.writeInt(self.f_lowid)             # LowID
        for _ in range(6):
            self.writeString()
        self.writeInt(self.f_trophies)
        self.writeInt(4)                        # state: friend list
        self.writeInt(0)
        self.writeInt(0)
        self.writeInt(0)
        self.writeBoolean(False)
        self.writeString()
        self.writeInt(0)
        self.writeBoolean(True)
        self.writeString(self.f_name)
        self.writeVint(100)
        self.writeVint(28000000 + self.f_icon)
        self.writeVint(43000000 + self.f_namecolor)
        self.writeVint(0)
