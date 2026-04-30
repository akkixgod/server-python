from Packets.Messages.Server.Battle.MatchMakingCancelledMessage import MatchMakingCancelledMessage
from Logic.Matchmaking import Matchmaker

from Utils.Reader import BSMessageReader


class CancelMatchMaking(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        pass

    def process(self):
        mode = getattr(self.player, 'matchmaking_mode', 'showdown')
        Matchmaker.dequeue(self.player, mode)
        self.player.matchmaking_mode = None
        MatchMakingCancelledMessage(self.client, self.player).send()