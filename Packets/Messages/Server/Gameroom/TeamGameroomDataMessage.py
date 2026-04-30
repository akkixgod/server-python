from Utils.Writer import Writer
from Database.DatabaseManager import DataBase
from Logic.Player import Players
from Logic.EventSlots import EventSlots


class TeamGameroomDataMessage(Writer):

    def __init__(self, client, player, room_id=None):
        super().__init__(client)
        self.id = 24124
        self.player = player
        self.room_id = room_id if room_id is not None else player.room_id

    def encode(self):
        room = Players.RoomsDict.get(self.room_id)
        if not room:
            self._encode_solo()
            return

        members = room["members"]
        member_count = len(members)

        self.writeVint(1)               # Team Mode
        self.writeVint(0)
        self.writeVint(member_count)    # Member count

        self.writeInt(0)                # Room High ID
        self.writeInt(self.room_id)     # Room Low ID

        self.writeVint(100)             # Timestamp
        self.writeVint(0)
        self.writeVint(0)
        self.writeVint(self.player.slot_index)

        self.writeScId(15, room["mapID"])  # Map ScID

        for low_id in members:
            member_state = room["members_data"].get(low_id, {})
            brawler_id = member_state.get("brawler_id", 0)
            is_ready   = member_state.get("isReady", 0)
            team       = member_state.get("team", 0)
            state      = member_state.get("state", 3)
            is_owner   = 1 if low_id == room["owner"] else 0

            if not DataBase.getRoomMemberData(self, low_id, brawler_id):
                continue

            self.writeVint(1)                               # Entry type
            self.writeVint(is_owner)                        # Is owner
            self.writeInt(0)                                # High ID
            self.writeInt(low_id)                           # Low ID

            self.writeScId(16, brawler_id)                  # Brawler ScID
            self.writeVint(0)
            self.writeVint(self.rm_brawler_trophies)
            self.writeVint(self.rm_brawler_trophies_rank)
            self.writeVint(self.rm_brawler_level)

            self.writeVint(state)                           # Player state (3 = not ready)
            self.writeVint(is_ready)                        # Is ready
            self.writeVint(team)                            # Team (0=blue, 1=red)
            self.writeVint(0)

            self.writeString(self.rm_name)
            self.writeVint(100)
            self.writeVint(28000000 + self.rm_icon)
            self.writeVint(43000000 + self.rm_namecolor)

            self.writeScId(0, 0)                            # Starpower

        self.writeVint(0)
        self.writeVint(0)
        self.writeVint(0)

    def _encode_solo(self):
        """Minimal solo searching state — sent when player is queuing without a party room."""
        p = self.player
        brawler_id = getattr(p, 'brawler_id', 0)
        brawler_trophies = p.brawlersTrophies.get(str(brawler_id), 0) if hasattr(p, 'brawlersTrophies') else 0
        level = p.Brawler_level.get(str(brawler_id), 1) if hasattr(p, 'Brawler_level') else 1

        self.writeVint(1)               # Team Mode
        self.writeVint(0)
        self.writeVint(1)               # 1 member

        self.writeInt(0)                # Room High ID
        self.writeInt(0)                # Room Low ID = 0

        self.writeVint(100)             # Timestamp
        self.writeVint(0)
        self.writeVint(0)
        self.writeVint(0)               # slot_index

        self.writeScId(15, getattr(p, 'map_id', 13))

        # Single member entry
        self.writeVint(1)               # Entry type
        self.writeVint(1)               # Is owner
        self.writeInt(0)                # High ID
        self.writeInt(p.low_id)         # Low ID

        self.writeScId(16, brawler_id)
        self.writeVint(0)
        self.writeVint(brawler_trophies)
        self.writeVint(0)               # rank
        self.writeVint(level)

        self.writeVint(3)               # state = searching / not ready
        self.writeVint(0)               # not ready
        self.writeVint(0)               # team blue
        self.writeVint(0)

        self.writeString(p.name)
        self.writeVint(100)
        self.writeVint(28000000 + getattr(p, 'profile_icon', 0))
        self.writeVint(43000000 + getattr(p, 'name_color', 0))

        self.writeScId(0, 0)            # no starpower

        self.writeVint(0)
        self.writeVint(0)
        self.writeVint(0)
