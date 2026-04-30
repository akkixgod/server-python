from Utils.Writer import Writer


class BattleTestMessage(Writer):
    """
    Packet 20405 (v18) — StartLoadingMessage in C# v27 (20559).
    Sent to each player when a battle session starts.

    Per-player struct derived from C# v27 BattlePlayer.Encode + DisplayData.Encode:
      WriteLong(AccountId)                    → writeInt(high) + writeInt(low)  8 B
      WriteVInt(PlayerIndex)
      WriteVInt(TeamIndex)
      WriteVInt(0)                            unknown
      WriteInt(0)                             unknown
      WriteDataReference(CharacterId)         → writeScId(16, brawler_id)
      WriteDataReference(skin / null)         → writeScId(29, skin_id)
      WriteBoolean(false)                     unknown
      WriteBoolean(false)                     unknown
      DisplayData.Encode:
        WriteString(Name)
        WriteVInt(100)                        level placeholder
        WriteVInt(ThumbnailId/icon)
        WriteVInt(43000000)                   name colour

    Header matches StartLoadingMessage (20559) but with a v18 countdown int prepended.
    """

    def __init__(self, client, session, receiving_slot_idx: int):
        super().__init__(client)
        self.id      = 20405
        self.session = session
        self.my_idx  = receiving_slot_idx

    def encode(self):
        session = self.session
        slots   = session.slots
        own     = slots[self.my_idx] if self.my_idx < len(slots) else None

        # --- Header ---
        self.writeInt(len(slots))             # player count
        self.writeInt(self.my_idx)            # OwnIndex
        self.writeInt(own.team_index if own else 0)  # receiving player's TeamIndex

        self.writeInt(len(slots))             # array size (repeated — matches C# v27)

        # --- Per-player entries ---
        for idx, slot in enumerate(slots):
            # AccountId as Long (8 bytes big-endian)
            self.writeInt(0)                  # high_id
            self.writeInt(slot.low_id)        # low_id

            self.writeVint(idx)               # PlayerIndex
            self.writeVint(slot.team_index)   # TeamIndex
            self.writeVint(0)                 # unknown
            self.writeInt(0)                  # unknown

            self.writeScId(16, slot.brawler_id)   # character ScId
            self.writeScId(29, slot.skin_id)      # skin ScId  (0 = default)

            self.writeBoolean(False)          # unknown flag
            self.writeBoolean(False)          # unknown flag

            # DisplayData.Encode
            self.writeString(slot.name)
            self.writeVint(100)               # level placeholder
            self.writeVint(28000000)          # thumbnail / profile icon
            self.writeVint(43000000)          # name colour

        # --- Game config tail (matches StartLoadingMessage) ---
        self.writeInt(0)              # empty array 1
        self.writeInt(0)              # empty array 2
        self.writeInt(0)              # random seed

        self.writeVint(1)             # GameMode (1 = Showdown / non-duo)
        self.writeVint(1)             # unknown
        self.writeVint(1)             # unknown
        self.writeBoolean(True)       # unknown flag
        self.writeVint(0)             # SpectateMode (0 = normal)
        self.writeVint(0)             # unknown

        # LocationId as ScId — row index in locations.csv (table 15)
        self.writeScId(15, session.map_id)
        self.writeBoolean(False)      # unknown
