from Utils.Writer import Writer


class BattleFrameMessage(Writer):
    """
    Packet 24109 (VisionUpdateMessage) — server→client lockstep frame.

    In C# v27 this carries a server-computed game-state BitStream.
    In our relay approach we forward all per-player input payloads verbatim
    so each client can advance its own deterministic simulation.

    Wire format (relay variant):
      VInt(tick)           — tick number
      VInt(0)              — HandledInputs (0 in relay mode)
      VInt(0)              — unknown
      VInt(0)              — viewers/spectators
      Boolean(false)       — unknown flag
      VInt(player_count)   — how many payloads follow (relay extension)
      For each player:
        Int(low_id)        — player identifier
        VInt(payload_len)  — byte length of input payload
        bytes(payload)     — raw ClientInputMessage bytes
    """

    FRAME_PACKET_ID = 24109  # VisionUpdateMessage (confirmed from C# v27)

    def __init__(self, client, tick: int, inputs: dict):
        super().__init__(client)
        self.id     = self.FRAME_PACKET_ID
        self.tick   = tick
        self.inputs = inputs  # {low_id: bytes}

    def encode(self):
        # Standard VisionUpdateMessage header
        self.writeVint(self.tick)
        self.writeVint(0)             # HandledInputs
        self.writeVint(0)             # unknown
        self.writeVint(0)             # viewers
        self.writeBoolean(False)      # unknown flag

        # Relay extension: per-player input payloads
        self.writeVint(len(self.inputs))
        for low_id, payload in self.inputs.items():
            self.writeInt(low_id)
            self.writeVint(len(payload))
            self.buffer += payload
