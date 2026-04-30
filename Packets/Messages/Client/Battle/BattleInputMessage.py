from Utils.Reader import BSMessageReader


class BattleInputMessage(BSMessageReader):
    """
    Client → Server, packet 10555 (ClientInputMessage, confirmed from C# v27).

    In v27 this arrives over UDP (BitStream bit-packed). In v18 it likely arrives
    over TCP. Either way we forward the raw bytes verbatim as part of the lockstep
    frame — no need to decode individual inputs for relay-only mode.

    The tick is encoded as bit-fields (not VInt), so extracting it cleanly requires
    a BitStream reader we don't have yet. For Phase 1 relay we treat the entire
    payload as opaque and just store it under the raw tick counter we maintain
    server-side (current_tick). This is safe because the client's own tick advances
    in step with our broadcast tick.
    """

    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.client  = client
        self.player  = player
        self._raw    = initial_bytes

    def decode(self):
        # We cannot decode BitStream tick without a bit-packing reader.
        # Store the whole payload for relay.
        self.payload = self._raw

    def process(self):
        battle_id = getattr(self.player, 'battle_id', None)
        if battle_id is None:
            return

        from Logic.Player import Players
        session = Players.Battles.get(battle_id)
        if session is None:
            return

        # Use server-side current_tick as the key (no decoded tick from packet)
        session.receive_input(self.player.low_id, session.current_tick, self.payload)
