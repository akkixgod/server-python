from Packets.Messages.Server.Leaderboard.TopGlobalPlayersDataMessage import GetLeaderboardGlobalOkMessage
from Packets.Messages.Server.Leaderboard.TopLocalPlayersDataMessage import GetLeaderboardLocalOkMessage
from Packets.Messages.Server.Leaderboard.TopGlobalClubsDataMessage import GetLeaderboardClubGlobalOkMessage
from Packets.Messages.Server.Leaderboard.TopLocalClubsDataMessage import GetLeaderboardClubLocalOkMessage
from Packets.Messages.Server.Leaderboard.TopBrawlerPlayersDataMessage import GetLeaderboardBrawlerOkMessage
from Database.DatabaseManager import DataBase

from Utils.Reader import BSMessageReader

LEADERBOARD_LIMIT = 200


class GetLeaderboardMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.is_local  = self.read_Vint()   # 0=global, 1=local/region
        self.type      = self.read_Vint()   # 1=players, 2=clubs, 3=brawler
        self.brawler_id = self.read_Vint()  # only used when type==3

    def process(self):
        all_players = DataBase.getAllPlayers(self)

        if self.type == 1:
            if self.is_local == 1:
                region = getattr(self.player, 'region', 'RU')
                filtered = [p for p in all_players if p.get('region', 'RU') == region]
            else:
                filtered = all_players

            filtered.sort(key=lambda p: p.get('trophies', 0), reverse=True)
            filtered = filtered[:LEADERBOARD_LIMIT]

            if self.is_local == 1:
                GetLeaderboardLocalOkMessage(self.client, self.player, filtered).send()
            else:
                GetLeaderboardGlobalOkMessage(self.client, self.player, filtered).send()

        elif self.type == 2:
            if self.is_local == 1:
                GetLeaderboardClubLocalOkMessage(self.client, self.player, self.type).send()
            else:
                GetLeaderboardClubGlobalOkMessage(self.client, self.player, self.type).send()

        elif self.type == 3:
            brawler_key = str(self.brawler_id)
            ranked = []
            for p in all_players:
                trophy = p.get('brawlersTrophies', {}).get(brawler_key, 0)
                if trophy > 0:
                    ranked.append((p, trophy))
            ranked.sort(key=lambda x: x[1], reverse=True)
            ranked = ranked[:LEADERBOARD_LIMIT]
            GetLeaderboardBrawlerOkMessage(
                self.client, self.player, ranked, self.brawler_id, self.is_local
            ).send()





