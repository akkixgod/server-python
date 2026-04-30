from Utils.Writer import Writer
from Database.DatabaseManager import DataBase
from Logic.Player import Players


class AddableFriendsMessage(Writer):

    def __init__(self, client, player):
        super().__init__(client)
        self.id = 20199
        self.player = player

    def encode(self):
        online_ids = [
            int(i) for i in Players.ClientDict.get("Clients", {}).keys()
            if int(i) != self.player.low_id and int(i) not in self.player.friends
        ]
        online_ids = online_ids[:10]

        self.writeInt(len(online_ids))
        for low_id in online_ids:
            if DataBase.getFriendData(self, low_id):
                self.writeInt(1)
                self.writeInt(0)                        # HighID
                self.writeInt(self.f_lowid)             # LowID
                for _ in range(6):
                    self.writeString()
                self.writeInt(self.f_trophies)
                self.writeInt(1)                        # state: not friend (can add)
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
