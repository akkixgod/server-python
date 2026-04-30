from Utils.Reader import BSMessageReader
from Database.DatabaseManager import DataBase, accounts
from Packets.Messages.Server.Friend.FriendListUpdateMessage import FriendListUpdateMessage
from Packets.Messages.Server.Friend.Events.AddFriendFailedMessage import AddFriendFailedMessage


class AddFriend(BSMessageReader):

    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.HighID = self.read_int()
        self.LowID = self.read_int()

    def process(self):
        if self.LowID == self.player.low_id:
            AddFriendFailedMessage(self.client, self.player).send()
            return

        target = accounts.find_one({'lowID': self.LowID})
        if not target:
            AddFriendFailedMessage(self.client, self.player).send()
            return

        if self.LowID not in self.player.friends:
            DataBase.addFriend(self, self.player.low_id, self.LowID)
            self.player.friends.append(self.LowID)

        # Send updated friend entry to us
        FriendListUpdateMessage(self.client, self.player, self.LowID).send()
        # Notify the added player if they're online
        FriendListUpdateMessage(self.client, self.player, self.player.low_id).sendWithLowID(self.LowID)
