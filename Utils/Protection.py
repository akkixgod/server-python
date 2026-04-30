import time
from threading import Lock


class Protection:
    _lock = Lock()

    # IP -> list of connection timestamps (rolling 30s window)
    _connections: dict = {}

    # IP -> list of registration timestamps (rolling 60s window)
    _registrations: dict = {}

    # IP -> unban timestamp
    _banned: dict = {}

    # thread_id -> {"count": int, "window_start": float, "violations": int}
    _packet_rates: dict = {}

    # ---- tuneable limits ----
    MAX_CONNECTIONS_PER_30S  = 8    # new TCP connections per IP per 30 s
    MAX_REGISTRATIONS_PER_60S = 3   # new accounts per IP per 60 s
    MAX_PACKETS_PER_SECOND   = 40   # packets/s per connection before warning
    MAX_PACKET_SIZE          = 32768 # bytes — packets larger than this are invalid
    BAN_DURATION             = 300   # seconds to ban an IP (5 min)

    # ------------------------------------------------------------------ #

    @classmethod
    def is_banned(cls, ip: str) -> bool:
        with cls._lock:
            unban = cls._banned.get(ip)
            if unban is None:
                return False
            if time.time() < unban:
                return True
            del cls._banned[ip]
            return False

    @classmethod
    def _ban(cls, ip: str, reason: str) -> None:
        cls._banned[ip] = time.time() + cls.BAN_DURATION
        print(f"[PROTECTION] Banned {ip} for {cls.BAN_DURATION}s — {reason}")

    # ------------------------------------------------------------------ #
    # 1. Connection rate check (call in Server.start before accept)
    # ------------------------------------------------------------------ #

    @classmethod
    def check_connection(cls, ip: str) -> bool:
        """Return False if the connection should be dropped."""
        with cls._lock:
            if ip in cls._banned and time.time() < cls._banned[ip]:
                print(f"[PROTECTION] Rejected banned IP: {ip}")
                return False

            now = time.time()
            window_start = now - 30
            times = cls._connections.get(ip, [])
            times = [t for t in times if t > window_start]
            times.append(now)
            cls._connections[ip] = times

            if len(times) > cls.MAX_CONNECTIONS_PER_30S:
                cls._ban(ip, f"connection flood ({len(times)} in 30 s)")
                return False

        return True

    # ------------------------------------------------------------------ #
    # 2. Per-packet rate check (call inside ClientThread.run per packet)
    # ------------------------------------------------------------------ #

    @classmethod
    def check_packet_rate(cls, thread_id: int, ip: str) -> bool:
        """Return False if this connection is flooding packets."""
        with cls._lock:
            now = time.time()
            state = cls._packet_rates.get(thread_id)
            if state is None:
                cls._packet_rates[thread_id] = {
                    "count": 1,
                    "window_start": now,
                    "violations": 0,
                }
                return True

            elapsed = now - state["window_start"]
            if elapsed >= 1.0:
                state["count"] = 1
                state["window_start"] = now
                state["violations"] = max(0, state["violations"] - 1)
            else:
                state["count"] += 1
                if state["count"] > cls.MAX_PACKETS_PER_SECOND:
                    state["violations"] += 1
                    if state["violations"] >= 3:
                        cls._ban(ip, f"packet flood ({state['count']}/s for 3+ s)")
                        return False
                    print(f"[PROTECTION] Packet spike from {ip}: "
                          f"{state['count']}/s (violation {state['violations']}/3)")
                    return False

        return True

    # ------------------------------------------------------------------ #
    # 3. Registration rate check (call in LoginMessage for new accounts)
    # ------------------------------------------------------------------ #

    @classmethod
    def check_registration(cls, ip: str) -> bool:
        """Return False if this IP is spamming account creation."""
        with cls._lock:
            now = time.time()
            window_start = now - 60
            times = cls._registrations.get(ip, [])
            times = [t for t in times if t > window_start]

            if len(times) >= cls.MAX_REGISTRATIONS_PER_60S:
                if len(times) >= cls.MAX_REGISTRATIONS_PER_60S * 2:
                    cls._ban(ip, f"registration flood ({len(times)} in 60 s)")
                print(f"[PROTECTION] Registration blocked from {ip}: "
                      f"{len(times)} accounts in 60 s")
                cls._registrations[ip] = times
                return False

            times.append(now)
            cls._registrations[ip] = times

        return True

    # ------------------------------------------------------------------ #
    # 4. Cleanup when a connection closes
    # ------------------------------------------------------------------ #

    @classmethod
    def cleanup_thread(cls, thread_id: int) -> None:
        with cls._lock:
            cls._packet_rates.pop(thread_id, None)
