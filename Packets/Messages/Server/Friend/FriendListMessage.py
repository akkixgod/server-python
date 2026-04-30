from Utils.Writer import Writer
from Database.DatabaseManager import DataBase


class FriendListMessage(Writer):

    def __init__(self, client, player):
        super().__init__(client)
        self.id = 20105
        self.player = player

    def encode(self):
        friends = self.player.friends
        self.writeVint(len(friends))
        for friend_id in friends:
            if DataBase.getFriendData(self, friend_id):
                self._write_entry(self.f_lowid, self.f_name, self.f_trophies, self.f_icon, self.f_namecolor)

    def _write_entry(self, low_id, name, trophies, icon, namecolor):
        self.writeVint(1)
        self.writeInt(0)        # HighID
        self.writeInt(low_id)   # LowID
        for _ in range(6):
            self.writeString()
        self.writeInt(trophies)
        self.writeInt(4)        # state: friend list
        self.writeInt(0)
        self.writeInt(0)
        self.writeInt(0)
        self.writeBoolean(False)
        self.writeString()
        self.writeInt(0)
        self.writeBoolean(True)
        self.writeString(name)
        self.writeVint(100)
        self.writeVint(28000000 + icon)
        self.writeVint(43000000 + namecolor)
        self.writeVint(0)
