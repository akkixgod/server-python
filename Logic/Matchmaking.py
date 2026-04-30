from __future__ import annotations

import itertools
import threading
import time
from typing import Dict, List

from Logic.BattleSession import BattleSession, PlayerSlot


# Minimum queue size before a battle is launched (set to 2 for Phase-7a smoke test)
# Ideal party size per mode. Matchmaker fills up to this many players.
# If fewer players are in queue after MATCHMAKE_TIMEOUT_S — starts anyway.
QUEUE_THRESHOLD: Dict[str, int] = {
    "showdown":     2,
    "duo_showdown": 2,
    "robo_rumble":  3,
}

# Seconds to wait before launching with fewer than threshold players
MATCHMAKE_TIMEOUT_S: float = 5.0

_battle_id_counter = itertools.count(1)

# track when the first player joined each mode's queue
_queue_since: Dict[str, float] = {}


class Matchmaker:
    _thread: threading.Thread = None
    _lock   = threading.Lock()

    @classmethod
    def start(cls) -> None:
        if cls._thread and cls._thread.is_alive():
            return
        cls._thread = threading.Thread(target=cls._loop, name="Matchmaker", daemon=True)
        cls._thread.start()
        print("[MATCHMAKING] Matchmaker started")

    @classmethod
    def enqueue(cls, player, mode: str = "showdown") -> None:
        from Logic.Player import Players
        if mode not in Players.MatchmakingQueue:
            Players.MatchmakingQueue[mode] = []
        queue = Players.MatchmakingQueue[mode]

        with cls._lock:
            if any(p.low_id == player.low_id for p in queue):
                return
            queue.append(player)
            if mode not in _queue_since:
                _queue_since[mode] = time.time()
            print(f"[MATCHMAKING] {player.low_id} queued for {mode} ({len(queue)} in queue)")

    @classmethod
    def dequeue(cls, player, mode: str = "showdown") -> None:
        from Logic.Player import Players
        queue = Players.MatchmakingQueue.get(mode)
        if queue is None:
            return
        with cls._lock:
            Players.MatchmakingQueue[mode] = [p for p in queue if p.low_id != player.low_id]

    @classmethod
    def _loop(cls) -> None:
        while True:
            time.sleep(0.200)
            cls._check_queues()

    @classmethod
    def _check_queues(cls) -> None:
        from Logic.Player import Players

        for mode, threshold in QUEUE_THRESHOLD.items():
            queue = Players.MatchmakingQueue.get(mode, [])
            while True:
                with cls._lock:
                    n = len(queue)
                    if n == 0:
                        _queue_since.pop(mode, None)
                        break

                    # Full lobby — start immediately
                    if n >= threshold:
                        batch = queue[:threshold]
                        Players.MatchmakingQueue[mode] = queue[threshold:]
                        queue = Players.MatchmakingQueue[mode]
                        _queue_since.pop(mode, None)
                    # Partial lobby — start after timeout (solo or small group)
                    elif time.time() - _queue_since.get(mode, time.time()) >= MATCHMAKE_TIMEOUT_S:
                        batch = list(queue)
                        Players.MatchmakingQueue[mode] = []
                        queue = []
                        _queue_since.pop(mode, None)
                        print(f"[MATCHMAKING] Timeout — launching {mode} with {len(batch)} player(s)")
                    else:
                        break

                if len(batch) == 1:
                    threading.Thread(
                        target=cls._launch_offline,
                        args=(mode, batch[0]),
                        daemon=True,
                    ).start()
                else:
                    cls._launch_battle(mode, batch)

    @classmethod
    def _get_socket(cls, player):
        try:
            return player.ClientDict["Clients"][str(player.low_id)]["SocketInfo"]
        except (KeyError, TypeError):
            return None

    @classmethod
    def _launch_offline(cls, mode: str, player) -> None:
        """Solo player — send TeamGameStartingMessage so client runs a bot battle locally."""
        from Packets.Messages.Server.Gameroom.TeamGameStartingMessage import TeamGameStartingMessage
        sock = cls._get_socket(player)
        if sock is None:
            print(f"[MATCHMAKING] No socket for {player.low_id}, skipping offline launch")
            return
        player.battle_id = None  # ensure offline path in AskForBattleEndMessage
        print(f"[MATCHMAKING] Solo offline {mode} for {player.low_id}, map {getattr(player, 'map_id', 0)}")
        try:
            TeamGameStartingMessage(sock, player).send()
        except Exception as e:
            print(f"[MATCHMAKING] TeamGameStartingMessage error for {player.low_id}: {e}")

    @classmethod
    def _launch_battle(cls, mode: str, players: List) -> None:
        from Logic.Player import Players

        battle_id = next(_battle_id_counter)

        # Use map_id from the first player (set from their selected event slot)
        map_id = getattr(players[0], 'map_id', None) or cls._get_event_map(mode)

        session = BattleSession(battle_id, mode, map_id)

        for idx, player in enumerate(players):
            slot = PlayerSlot(
                low_id     = player.low_id,
                name       = player.name,
                brawler_id = player.brawler_id,
                skin_id    = player.skin_id,
                trophies   = player.trophies,
                level      = player.Brawler_level.get(str(player.brawler_id), 1),
                team_index = idx,
                socket     = cls._get_socket(player),
                player     = player,
            )
            session.add_player(slot)
            player.battle_id        = battle_id
            player.battle_slot_index = idx

        Players.Battles[battle_id] = session

        print(f"[MATCHMAKING] Battle {battle_id:x} created — mode={mode}, "
              f"map={map_id}, players={[p.low_id for p in players]}")

        # Start in a fresh thread so _check_queues doesn't block
        threading.Thread(target=session.start, name=f"BattleStart-{battle_id:x}", daemon=True).start()

    @staticmethod
    def _get_event_map(mode: str) -> int:
        """Read the current map_id for this mode from JSON/events.json."""
        import json
        MODE_TO_SLOT = {
            "showdown":     "1",
            "brawl_ball":   "0",
            "heist":        "2",
            "gem_grab":     "3",
            "bounty":       "4",
            "robo_rumble":  "5",
            "duo_showdown": "6",
        }
        slot = MODE_TO_SLOT.get(mode, "1")
        try:
            with open("JSON/events.json", "r", encoding="utf-8") as f:
                data = json.load(f)
            return data[slot]["ID"]
        except Exception:
            return 13   # fallback: first Showdown map
