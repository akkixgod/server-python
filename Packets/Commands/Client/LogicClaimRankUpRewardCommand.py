from Database.DatabaseManager import DataBase
from Packets.Commands.Server.LogicBoxDataCommand import LogicBoxDataCommand
from Packets.Commands.Server.LogicBrawlerDataCommand import LogicBrawlerDataCommand
from Packets.Messages.Server.Login.LoginFailedMessage import LoginFailedMessage
from Packets.Commands.Server.ShopResponse import ShopResponse
from Packets.Commands.Server.LogicTicketsDataCommand import LogicTicketsDataCommand
from Packets.Messages.Server.Home.OwnHomeDataMessage import OwnHomeDataMessage

from Utils.Reader import BSMessageReader

class LogicClaimRankUpRewardCommand(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.read_Vint()
        self.read_Vint()
        self.read_Vint()
        self.read_Vint()
        self.read_Vint()
        self.brawlerID = self.read_Vint()

    def process(self):
        tier = self.player.trophy_road

        if tier in [1, 3, 5, 11, 14, 18, 20, 27, 31, 33, 37, 40, 42, 49, 52, 55, 58, 60, 62, 65, 67, 70, 73, 75, 77, 79, 80, 84, 85, 89, 93]:
            if tier in [1, 3, 5, 11, 14, 20, 27, 33, 37, 40, 42, 49, 52, 62, 67, 77, 79, 84]:
                self.player.box_id = 0
                LogicBoxDataCommand(self.client, self.player, 1, 1).send()
            elif tier in [18, 31, 58, 73]:
                self.player.box_id = 1
                LogicBoxDataCommand(self.client, self.player, 1, 1).send()
            elif tier in [55, 60, 65, 70, 75, 80, 85, 89, 93]:
                self.player.box_id = 3
                LogicBoxDataCommand(self.client, self.player, 1, 1).send()
        elif tier in [16, 19, 23, 26, 29, 32, 36, 39, 41, 44, 46, 48, 50, 54, 57, 63, 66, 69, 71, 74, 78, 81, 83, 86, 87, 88, 90, 91, 92, 94]:
            if tier in [16, 19, 23, 26, 29, 32, 36, 39, 44, 46, 50, 54, 57, 66, 69, 71, 74, 81]:
                count = 50
            elif tier in [41, 63, 78, 83, 86, 88, 90, 92, 94]:
                count = 150
            elif tier in [48, 87, 91]:
                count = 300
            else:
                count = 0
            if count:
                ShopResponse(self.client, self.player, 1, {"id": 7}, count).send()
                self.player.gold += count
                DataBase.replaceValue(self, 'gold', self.player.gold)
        elif tier in [4, 8, 12, 21]:
            pass
        elif tier == 7:
            ShopResponse(self.client, self.player, 1, {"id": 2}, 200).send()
            self.player.tokensdoubler += 200
            DataBase.replaceValue(self, 'tokensdoubler', self.player.tokensdoubler)
        elif tier == 51:
            ShopResponse(self.client, self.player, 1, {"id": 2}, 600).send()
            self.player.tokensdoubler += 600
            DataBase.replaceValue(self, 'tokensdoubler', self.player.tokensdoubler)
        elif tier == 24:
            count = 10
            LogicTicketsDataCommand(self.client, self.player, count).send()
            self.player.tickets += count
            DataBase.replaceValue(self, "tickets", self.player.tickets)
        elif tier in [9, 13, 17, 22, 28, 30, 34, 38, 43, 47, 53, 56, 59, 61, 64, 68, 72, 76, 82]:
            if tier in [9, 13, 17, 22, 30, 34, 43, 47, 53, 56, 59, 61, 64, 72, 76, 82]:
                count = 25
            elif tier in [28, 68]:
                count = 75
            elif tier == 38:
                count = 150
            else:
                count = 0
            if count:
                ShopResponse(self.client, self.player, 1, {"id": 6, "scid": self.brawlerID}, count).send()
                k = str(self.brawlerID)
                self.player.brawlers_upgradium[k] = self.player.brawlers_upgradium.get(k, 0) + count
                DataBase.replaceValue(self, 'brawlersUpgradePoints', self.player.brawlers_upgradium)
        elif tier in [2, 6, 10, 15, 25, 35, 45]:
            brawler_map = {2: 8, 6: 1, 10: 2, 15: 7, 25: 3, 35: 9, 45: 14}
            LogicBrawlerDataCommand(self.client, self.player, brawler_map[tier], 1).send()

        # Single DB write at the end — replaces 30+ replaceValue/loadAccount calls
        self.player.trophy_road = tier + 1
        DataBase.replaceValue(self, "leagueReward", self.player.trophy_road)
        OwnHomeDataMessage(self.client, self.player).send()
