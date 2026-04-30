from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, List, Optional


class BattleState(Enum):
    WAITING  = auto()
    STARTING = auto()
    RUNNING  = auto()
    ENDED    = auto()


@dataclass
class PlayerSlot:
    low_id:     int
    name:       str
    brawler_id: int
    skin_id:    int
    trophies:   int
    level:      int
    team_index: int
    alive:      bool  = True
    final_rank: int   = 0
    socket:     object = field(default=None, repr=False)
    player:     object = field(default=None, repr=False)  # Player instance for reward routing


class BattleSession:
    def __init__(self, battle_id: int, mode: str, map_id: int):
        self.battle_id:          int              = battle_id
        self.mode:               str              = mode
        self.map_id:             int              = map_id
        self.slots:              List[PlayerSlot] = []
        self.state:              BattleState      = BattleState.WAITING
        self.current_tick:       int              = 0
        # tick -> {low_id: raw_bytes}
        self.tick_inputs:        Dict[int, Dict[int, bytes]] = {}
        self.last_broadcast_ts:  float            = time.time()
        self.lock:               threading.Lock   = threading.Lock()
        # low_id -> {"rank": int, "result": int}
        self.client_results:     Dict[int, dict]  = {}
        self.rewarded:           bool             = False
        self._tick_thread:       Optional[threading.Thread] = None

    # ------------------------------------------------------------------ #
    # Slot management
    # ------------------------------------------------------------------ #

    def add_player(self, slot: PlayerSlot) -> None:
        with self.lock:
            self.slots.append(slot)

    def _alive_ids(self) -> List[int]:
        return [s.low_id for s in self.slots if s.alive]

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def start(self) -> None:
        """Transition WAITING → RUNNING, send BattleTestMessage to all, launch tick loop."""
        with self.lock:
            if self.state != BattleState.WAITING:
                return
            self.state = BattleState.STARTING

        # Import here to avoid circular-import at module level
        from Packets.Messages.Server.Battle.BattleTestMessage import BattleTestMessage

        for idx, slot in enumerate(self.slots):
            try:
                BattleTestMessage(slot.socket, self, idx).send()
            except Exception as e:
                print(f"[BATTLE] BattleTestMessage send error for {slot.low_id}: {e}")

        with self.lock:
            self.state              = BattleState.RUNNING
            self.last_broadcast_ts  = time.time()

        self._tick_thread = threading.Thread(
            target=self._tick_loop,
            name=f"BattleTick-{self.battle_id:x}",
            daemon=True,
        )
        self._tick_thread.start()
        print(f"[BATTLE] Session {self.battle_id:x} started — {len(self.slots)} players, map {self.map_id}")

    def end(self, reason: str = "normal") -> None:
        """Transition any state → ENDED and clean up."""
        with self.lock:
            if self.state == BattleState.ENDED:
                return
            self.state = BattleState.ENDED

        print(f"[BATTLE] Session {self.battle_id:x} ended — {reason}")

        from Logic.Player import Players
        for slot in self.slots:
            if slot.player is not None:
                slot.player.battle_id = None
        Players.Battles.pop(self.battle_id, None)

    def cleanup(self) -> None:
        self.end("cleanup")

    # ------------------------------------------------------------------ #
    # Disconnect handling
    # ------------------------------------------------------------------ #

    def handle_disconnect(self, low_id: int) -> None:
        with self.lock:
            for slot in self.slots:
                if slot.low_id == low_id and slot.alive:
                    slot.alive     = True  # keep entry but mark as ghost
                    slot.alive     = False
                    alive_count    = sum(1 for s in self.slots if s.alive)
                    print(f"[BATTLE] {low_id} disconnected; {alive_count} alive remain")
                    break

        alive = self._alive_ids()
        if len(alive) <= 1:
            self.end("last-player-standing")

    # ------------------------------------------------------------------ #
    # Input ingestion
    # ------------------------------------------------------------------ #

    MAX_PAYLOAD_BYTES = 512   # sanity cap on per-input payload size

    def receive_input(self, low_id: int, tick: int, payload: bytes) -> None:
        # Anti-cheat guards
        if len(payload) > self.MAX_PAYLOAD_BYTES:
            print(f"[BATTLE] Oversized input from {low_id} ({len(payload)} B) — drop")
            return
        with self.lock:
            # Reject stale ticks and wildly future ticks
            if tick < self.current_tick - 2 or tick > self.current_tick + 4:
                return
            # Reject inputs from players not in this session
            if not any(s.low_id == low_id for s in self.slots):
                return
            self.tick_inputs.setdefault(tick, {})[low_id] = payload

    # ------------------------------------------------------------------ #
    # Tick loop (runs in its own daemon thread)
    # ------------------------------------------------------------------ #

    def _tick_loop(self) -> None:
        TICK_INTERVAL   = 0.050   # 20 Hz
        FRAME_TIMEOUT   = 0.250   # wait this long for late inputs
        # Solo sessions (1 player) never timeout — client runs its own deterministic sim
        MAX_MISSED_TICKS = 999 if len(self.slots) == 1 else 5

        missed: Dict[int, int] = {s.low_id: 0 for s in self.slots}

        while True:
            with self.lock:
                if self.state == BattleState.ENDED:
                    return

            tick_start = time.time()
            T = self.current_tick

            # Wait up to FRAME_TIMEOUT for all alive players to submit tick T
            deadline = tick_start + FRAME_TIMEOUT
            while time.time() < deadline:
                with self.lock:
                    have = set(self.tick_inputs.get(T, {}).keys())
                    need = set(self._alive_ids())
                if need.issubset(have):
                    break
                time.sleep(0.005)

            with self.lock:
                inputs_for_tick = self.tick_inputs.pop(T, {})
                alive_slots = [s for s in self.slots if s.alive]

            # Fill missing inputs with empty bytes; track missed-tick counter
            frame_inputs: Dict[int, bytes] = {}
            for slot in alive_slots:
                if slot.low_id in inputs_for_tick:
                    frame_inputs[slot.low_id] = inputs_for_tick[slot.low_id]
                    missed[slot.low_id] = max(0, missed.get(slot.low_id, 0) - 1)
                else:
                    frame_inputs[slot.low_id] = b''
                    missed[slot.low_id] = missed.get(slot.low_id, 0) + 1
                    if missed[slot.low_id] >= MAX_MISSED_TICKS:
                        print(f"[BATTLE] {slot.low_id} timed out (missed {MAX_MISSED_TICKS} ticks)")
                        slot.alive = False

            # Broadcast frame to all alive players
            self._broadcast_frame(T, frame_inputs)

            now = time.time()
            with self.lock:
                self.current_tick      += 1
                # Only reset timestamp if at least one player contributed an input
                if any(v for v in frame_inputs.values()):
                    self.last_broadcast_ts = now

            # Stall-detect: all players gone quiet for > 10 s
            if now - self.last_broadcast_ts > 10:
                self.end("inactivity-timeout")
                return

            # Sleep to maintain 20 Hz cadence
            elapsed = time.time() - tick_start
            sleep_for = TICK_INTERVAL - elapsed
            if sleep_for > 0:
                time.sleep(sleep_for)

    def _broadcast_frame(self, tick: int, inputs: Dict[int, bytes]) -> None:
        """Send a BattleFrameMessage to every alive socket."""
        try:
            from Packets.Messages.Server.Battle.BattleFrameMessage import BattleFrameMessage
        except ImportError:
            return  # not yet implemented (Phase 4)

        for slot in self.slots:
            if not slot.alive or slot.socket is None:
                continue
            try:
                BattleFrameMessage(slot.socket, tick, inputs).send()
            except Exception:
                pass
