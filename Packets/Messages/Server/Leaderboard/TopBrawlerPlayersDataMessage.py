from Utils.Writer import Writer


class GetLeaderboardBrawlerOkMessage(Writer):
    """
    Packet 24403 — top players for a specific brawler.
    ranked: list of (player_dict, brawler_trophy_count) sorted desc.
    """

    def __init__(self, client, player, ranked, brawler_id, is_local):
        super().__init__(client)
        self.id         = 24403
        self.player     = player
        self.ranked     = ranked        # [(player_dict, trophies), ...]
        self.brawler_id = brawler_id
        self.is_local   = is_local

    def encode(self):
        index_of_player = 0
        region = getattr(self.player, 'region', 'RU') if self.is_local else ''

        self.writeVint(3)                           # leaderboard type = brawler
        self.writeScId(16, self.brawler_id)         # brawler ScId
        self.writeString(region if self.is_local else None)

        self.writeVint(len(self.ranked))

        for pos, (p, brawler_trophies) in enumerate(self.ranked, start=1):
            if p.get('lowID') == self.player.low_id:
                index_of_player = pos

            self.writeVint(0)                                   # high ID
            self.writeVint(p['lowID'])                          # low ID

            self.writeVint(1)
            self.writeVint(brawler_trophies)                    # brawler trophies

            self.writeVint(1)

            club_name = ''
            self.writeString(club_name)                         # club name
            self.writeString(p.get('name', ''))                 # player name

            self.writeVint(1)                                   # level placeholder
            self.writeVint(28000000 + p.get('profileIcon', 0))  # icon
            self.writeVint(43000000 + p.get('namecolor', 0))    # name colour
            self.writeVint(0)

        self.writeVint(0)
        self.writeVint(index_of_player)
        self.writeVint(0)
        self.writeVint(0)
        self.writeString(region if self.is_local else 'RO')
