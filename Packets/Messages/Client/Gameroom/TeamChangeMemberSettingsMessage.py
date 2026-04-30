from Logic.Player import Players
from Packets.Messages.Server.Gameroom.TeamGameroomDataMessage import TeamGameroomDataMessage

from Utils.Reader import BSMessageReader


SKIN_TO_BRAWLER = {
    0: 0, 29: 0, 52: 0,
    1: 1, 2: 1, 69: 1,
    3: 2, 25: 2, 64: 2,
    4: 3, 5: 3, 58: 3, 72: 3,
    9: 4, 26: 4, 68: 4,
    10: 5, 11: 5,
    12: 6, 27: 6, 59: 6,
    13: 7, 44: 7, 47: 7,
    14: 8, 15: 8, 60: 8,
    6: 9, 56: 9, 57: 9,
    7: 10, 28: 10, 30: 10,
    18: 11, 50: 11, 63: 11,
    19: 12, 20: 12, 49: 12,
    21: 13, 71: 13,
    22: 14,
    23: 15,
    24: 16,
    32: 17,
    34: 18, 70: 18,
    41: 19, 61: 19,
    42: 20, 45: 20,
    67: 21,
    62: 23,
}


class TeamChangeMemberSettingsMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.read_Vint()
        self.read_Vint()
        self.player.skin_id = self.read_Vint()
        self.player.brawler_id = SKIN_TO_BRAWLER.get(self.player.skin_id, self.player.brawler_id)

    def process(self):
        if self.player.room_id in Players.RoomsDict:
            room = Players.RoomsDict[self.player.room_id]
            if self.player.low_id in room["members_data"]:
                room["members_data"][self.player.low_id]["brawler_id"] = self.player.brawler_id
        TeamGameroomDataMessage(self.client, self.player).sendToAllInRoom(self.player.room_id)
