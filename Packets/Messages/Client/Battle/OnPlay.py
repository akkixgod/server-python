import time
from Logic.EventSlots import EventSlots
from Database.DatabaseManager import DataBase
from Logic.Matchmaking import Matchmaker
from Utils.Reader import BSMessageReader

# Map event slot index to matchmaking mode
_SLOT_TO_MODE = {
    0: "showdown",
    1: "showdown",
    2: "showdown",
    3: "showdown",
    4: "showdown",
    5: "robo_rumble",
    6: "duo_showdown",
}


class OnPlay(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.read_Vint()
        self.CardID = self.read_Vint()
        self.read_Vint()
        self.MapIndex = self.read_Vint()

    def process(self):
        self.player.battle_start_time = time.time()

        data = EventSlots.loadEvents(self)
        slot_key = str(self.MapIndex - 1)
        self.player.map_id = data[slot_key]['ID'] if slot_key in data else 13

        mode = _SLOT_TO_MODE.get(self.MapIndex - 1, "showdown")
        self.player.matchmaking_mode = mode
        Matchmaker.enqueue(self.player, mode)
