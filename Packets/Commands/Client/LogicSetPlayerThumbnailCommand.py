from Database.DatabaseManager import DataBase
from Utils.Reader import BSMessageReader

# Maps thumbnail ScId row index to unlock requirement.
# Data source: GameAssets/csv_logic/player_thumbnails.csv
# Character indices match characters.csv row order (0=Shelly, 1=Colt, 2=Bull, ...)
# Base icons (0-2, 19-23) are exp-level-gated, but since OwnHomeDataMessage sends
# exp=99999 the client shows them all as available, so we allow them server-side too.
_THUMBNAIL_REQS = {
    0:  ('free',   None),   # base1
    1:  ('free',   None),   # base2  (exp 10, unlocked via exp=99999)
    2:  ('free',   None),   # base3  (exp 20)
    3:  ('hero',   0),      # Shelly
    4:  ('hero',   1),      # Colt
    5:  ('hero',   3),      # Brock
    6:  ('hero',   7),      # Jessie
    7:  ('hero',   8),      # Nita
    8:  ('hero',   9),      # Dynamike
    9:  ('hero',   10),     # El Primo
    10: ('hero',   2),      # Bull
    11: ('hero',   4),      # Ricochet
    12: ('hero',   6),      # Barley
    13: ('hero',   13),     # Poco
    14: ('hero',   11),     # Mortis
    15: ('hero',   14),     # Bo
    16: ('hero',   5),      # Spike
    17: ('hero',   12),     # Crow
    18: ('hero',   15),     # Piper
    19: ('free',   None),   # base4  (exp 40)
    20: ('free',   None),   # base5  (exp 60)
    21: ('free',   None),   # base6  (exp 80)
    22: ('free',   None),   # base7  (exp 100)
    23: ('free',   None),   # base8  (exp 120)
    24: ('trophy', 500),
    25: ('trophy', 1000),
    26: ('trophy', 2000),
    27: ('trophy', 3000),
    28: ('hero',   16),     # Pam
    29: ('hero',   17),     # Tara
    30: ('trophy', 5000),
    31: ('trophy', 7000),
    32: ('trophy', 10000),
    33: ('trophy', 13000),
    34: ('hero',   18),     # Darryl
    35: ('hero',   19),     # Penny
    36: ('hero',   20),     # Frank
    37: ('hero',   23),     # Leon
    38: ('hero',   21),     # Gene
    39: ('hero',   25),     # Carl
    40: ('hero',   24),     # Rosa
}


def _is_icon_unlocked(player, icon_id: int) -> bool:
    req = _THUMBNAIL_REQS.get(icon_id)
    if req is None:
        return False
    kind, val = req
    if kind == 'free':
        return True
    if kind == 'trophy':
        return player.trophies >= val
    if kind == 'hero':
        return player.BrawlersUnlockedState.get(str(val), 0) == 1
    return False


class LogicSetPlayerThumbnailCommand(BSMessageReader):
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
        self.requested_icon = self.read_Vint()

    def process(self):
        if _is_icon_unlocked(self.player, self.requested_icon):
            self.player.profile_icon = self.requested_icon
            DataBase.replaceValue(self, 'profileIcon', self.player.profile_icon)
