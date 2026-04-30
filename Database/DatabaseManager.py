import json
import os
import sqlite3
import threading
import time

from Logic.Player import Players
from colorama import Fore, Style

with open("config.json", "r") as data:
    config = json.load(data)

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server.db")
DB_PATH = os.path.abspath(DB_PATH)

_local = threading.local()
_init_lock = threading.Lock()


def _get_conn():
    """One SQLite connection per thread (sqlite3 connections aren't thread-safe)."""
    if not hasattr(_local, "conn"):
        conn = sqlite3.connect(DB_PATH, timeout=30, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA foreign_keys=ON")
        _local.conn = conn
    return _local.conn


def _init_schema():
    with _init_lock:
        conn = sqlite3.connect(DB_PATH)
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS accounts (
                token  TEXT PRIMARY KEY,
                low_id INTEGER UNIQUE,
                data   TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_accounts_low_id ON accounts(low_id);

            CREATE TABLE IF NOT EXISTS gamerooms (
                room_id INTEGER PRIMARY KEY,
                data    TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS clubs (
                club_id INTEGER PRIMARY KEY,
                data    TEXT NOT NULL
            );
        """)
        conn.commit()
        conn.close()


_init_schema()
print(Fore.GREEN + f"[Database] SQLite ready: {DB_PATH}" + Style.RESET_ALL)


# --- in-memory player cache (write-behind) --- #

_player_cache = {}          # token -> dict
_lowid_to_token = {}        # low_id -> token (for fast lookup)
_dirty_tokens = set()       # tokens with unflushed changes
_cache_lock = threading.Lock()


def _cache_put(token, data):
    token = str(token)
    _player_cache[token] = data
    low_id = data.get("lowID")
    if low_id is not None:
        _lowid_to_token[int(low_id)] = token


# --- internal helpers --- #

def _get_account(token):
    token = str(token)
    with _cache_lock:
        if token in _player_cache:
            return _player_cache[token]
    cur = _get_conn().execute("SELECT data FROM accounts WHERE token = ?", (token,))
    row = cur.fetchone()
    if not row:
        return None
    data = json.loads(row["data"])
    with _cache_lock:
        _cache_put(token, data)
    return data


def _get_account_by_lowid(low_id):
    low_id = int(low_id)
    with _cache_lock:
        token = _lowid_to_token.get(low_id)
        if token and token in _player_cache:
            return _player_cache[token]
    cur = _get_conn().execute("SELECT data FROM accounts WHERE low_id = ?", (low_id,))
    row = cur.fetchone()
    if not row:
        return None
    data = json.loads(row["data"])
    token = data.get("token")
    if token:
        with _cache_lock:
            _cache_put(str(token), data)
    return data


def _save_account(token, data):
    """Write-behind: mutate cache + mark dirty. SQLite write happens in flush."""
    token = str(token)
    with _cache_lock:
        _cache_put(token, data)
        _dirty_tokens.add(token)


def _flush_account_to_db(token):
    """Persist a single token to SQLite (called by flush_account / periodic flusher)."""
    token = str(token)
    with _cache_lock:
        data = _player_cache.get(token)
        if data is None or token not in _dirty_tokens:
            return
        payload = json.dumps(data)
        low_id = data.get("lowID")
        _dirty_tokens.discard(token)
    _get_conn().execute(
        "UPDATE accounts SET data = ?, low_id = ? WHERE token = ?",
        (payload, low_id, token),
    )


def _periodic_flusher():
    while True:
        time.sleep(30)
        try:
            with _cache_lock:
                tokens = list(_dirty_tokens)
            for t in tokens:
                try:
                    _flush_account_to_db(t)
                except Exception:
                    pass
        except Exception:
            pass


_flusher_thread = threading.Thread(target=_periodic_flusher, daemon=True, name="db-flusher")
_flusher_thread.start()


def _get_gameroom(room_id):
    cur = _get_conn().execute("SELECT data FROM gamerooms WHERE room_id = ?", (int(room_id),))
    row = cur.fetchone()
    return json.loads(row["data"]) if row else None


def _save_gameroom(room_id, data):
    _get_conn().execute(
        "UPDATE gamerooms SET data = ? WHERE room_id = ?",
        (json.dumps(data), int(room_id)),
    )


def _get_club(club_id):
    cur = _get_conn().execute("SELECT data FROM clubs WHERE club_id = ?", (int(club_id),))
    row = cur.fetchone()
    return json.loads(row["data"]) if row else None


def _save_club(club_id, data):
    _get_conn().execute(
        "UPDATE clubs SET data = ? WHERE club_id = ?",
        (json.dumps(data), int(club_id)),
    )


# --- Collection shims (drop-in for pymongo-style `find_one`) --- #

class _AccountsShim:
    def find_one(self, query):
        if "lowID" in query:
            return _get_account_by_lowid(query["lowID"])
        if "token" in query:
            return _get_account(query["token"])
        return None

    def find(self, query=None):
        cur = _get_conn().execute("SELECT data FROM accounts")
        return [json.loads(r["data"]) for r in cur.fetchall()]


class _ClubsShim:
    def find_one(self, query):
        if "clubID" in query:
            return _get_club(query["clubID"])
        return None

    def find(self, query=None):
        cur = _get_conn().execute("SELECT data FROM clubs")
        return [json.loads(r["data"]) for r in cur.fetchall()]


class _GameroomsShim:
    def find_one(self, query):
        if "room_id" in query:
            return _get_gameroom(query["room_id"])
        return None


accounts = _AccountsShim()
clubs = _ClubsShim()
gamerooms = _GameroomsShim()


# --- Public API (signature-compatible with the old MongoDB version) --- #

class DataBase:
    def loadAccount(self):
        user_data = _get_account(self.player.token)
        if user_data:
            self.player.name = user_data["name"]
            self.player.vip = user_data["vip"]
            self.player.tutorial = user_data["tutorial"]
            self.player.trophy_road = user_data["leagueReward"]
            self.player.low_id = user_data["lowID"]
            self.player.IsFacebookLinked = user_data["isFBLinked"]
            self.player.FacebookID = user_data["facebookID"]
            self.player.club_low_id = user_data["clubID"]
            self.player.club_role = user_data["clubRole"]
            self.player.player_experience = user_data["playerExp"]
            self.player.solo_wins = user_data["soloWins"]
            self.player.duo_wins = user_data["duoWins"]
            self.player.ThreeVSThree_wins = user_data["3vs3Wins"]
            self.player.best_robo_time = user_data.get("bestRoboTime", 0)
            self.player.best_big_brawler_time = user_data.get("bestBigBrawlerTime", 0)
            self.player.gems = user_data["gems"]
            self.player.gold = user_data["gold"]
            self.player.star_points = user_data["starpoints"]
            self.player.tickets = user_data["tickets"]
            self.player.tokensdoubler = user_data["tokensdoubler"]
            self.player.battle_tokens = user_data["battleTokens"]
            self.player.brawler_id = user_data["brawlerID"]
            self.player.skin_id = user_data["skinID"]
            self.player.profile_icon = user_data["profileIcon"]
            self.player.brawl_boxes = user_data["brawlBoxes"]
            self.player.big_boxes = user_data["bigBoxes"]
            self.player.brawlers_skins = user_data["brawlersSkins"]
            self.player.name_color = user_data["namecolor"]
            self.player.gadget = user_data["gadget"]
            self.player.starpower = user_data["starpower"]
            self.player.DoNotDistrubMessage = user_data["DoNotDistrub"]
            self.player.room_id = user_data["roomID"]
            self.player.brawlers_trophies_in_rank = user_data["brawlersTrophiesForRank"]
            self.player.brawlers_upgradium = user_data["brawlersUpgradePoints"]
            self.player.Brawler_level = user_data["brawlerPowerLevel"]
            self.player.Brawler_starPower = user_data["brawlerStarPower"]
            self.player.Brawler_newTag = user_data["brawlerNewTag"]
            self.player.brawlers_trophies = user_data["brawlersTrophies"]
            self.player.UnlockedSkins = user_data["UnlockedSkins"]
            self.player.see = user_data["see"]
            self.player.wiver = user_data["wiver"]
            self.player.namecost = user_data["namecost"]
            self.player.friends = user_data.get("friends", [])

            if self.player.UnlockType == "Off":
                self.player.BrawlersUnlockedState = user_data["UnlockedBrawlers"]

            player_total_trophies = 0
            for BrawlerID in self.player.brawlers_trophies.keys():
                player_total_trophies += self.player.brawlers_trophies[BrawlerID]
            self.player.trophies = player_total_trophies
            DataBase.replaceValue(self, 'trophies', self.player.trophies)

            if self.player.trophies < user_data["highesttrophies"]:
                self.player.highest_trophies = user_data["highesttrophies"]
            else:
                self.player.highest_trophies = self.player.trophies

            DataBase.replaceValue(self, 'highesttrophies', self.player.highest_trophies)

    @staticmethod
    def get_next_low_id():
        """Return next sequential low_id (1, 2, 3, ...) for short player tags."""
        cur = _get_conn().execute("SELECT COALESCE(MAX(low_id), 0) + 1 FROM accounts")
        return cur.fetchone()[0]

    @staticmethod
    def flush_account(token):
        """Force-flush a single player's cached data to SQLite (call on disconnect)."""
        if token is None:
            return
        token = str(token)
        _flush_account_to_db(token)
        with _cache_lock:
            data = _player_cache.pop(token, None)
            if data is not None:
                low_id = data.get("lowID")
                if low_id is not None:
                    _lowid_to_token.pop(int(low_id), None)

    @staticmethod
    def flush_all():
        """Flush every dirty cached player to SQLite (call on shutdown)."""
        with _cache_lock:
            tokens = list(_dirty_tokens)
        for t in tokens:
            try:
                _flush_account_to_db(t)
            except Exception:
                pass

    def createAccount(self):
        Players.CreateNewBrawlersList()
        data = {
            "token": str(self.player.token),
            "name": self.player.name,
            "lowID": self.player.low_id,
            "vip": 0,
            "clubID": 0,
            "clubRole": 0,
            "friends": [],
            "isFBLinked": 0,
            "facebookID": self.player.FacebookID,
            "tutorial": self.player.tutorial,
            "leagueReward": 1,
            "playerExp": self.player.player_experience,
            "soloWins": self.player.solo_wins,
            "duoWins": self.player.duo_wins,
            "3vs3Wins": self.player.ThreeVSThree_wins,
            "bestRoboTime": 0,
            "bestBigBrawlerTime": 0,
            "gems": self.player.gems,
            "gold": self.player.gold,
            "starpoints": self.player.star_points,
            "tokensdoubler": self.player.tokensdoubler,
            "battleTokens": self.player.battle_tokens,
            "tickets": self.player.tickets,
            "UnlockedSkins": self.player.UnlockedSkins,
            "brawlerID": 0,
            "skinID": 0,
            "trophies": self.player.trophies,
            "highesttrophies": self.player.trophies,
            "profileIcon": 0,
            "namecolor": self.player.name_color,
            "brawlBoxes": self.player.brawl_boxes,
            "bigBoxes": self.player.big_boxes,
            "gadget": 255,
            "starpower": 76,
            "DoNotDistrub": 0,
            "roomID": 0,
            "brawlersSkins": self.player.brawlers_skins,
            "brawlersTrophies": self.player.brawlers_trophies,
            "brawlersTrophiesForRank": self.player.brawlers_trophies_in_rank,
            "brawlersUpgradePoints": self.player.brawlers_upgradium,
            "brawlerPowerLevel": self.player.Brawler_level,
            "brawlerStarPower": self.player.Brawler_starPower,
            "brawlerNewTag": self.player.Brawler_newTag,
            "UnlockedBrawlers": self.player.BrawlersUnlockedState,
            "see": self.player.see,
            "wiver": self.player.wiver,
            "namecost": self.player.namecost,
        }
        _get_conn().execute(
            "INSERT OR REPLACE INTO accounts (token, low_id, data) VALUES (?, ?, ?)",
            (str(self.player.token), int(self.player.low_id), json.dumps(data)),
        )
        with _cache_lock:
            _cache_put(str(self.player.token), data)

    def getAllPlayers(self):
        cur = _get_conn().execute("SELECT data FROM accounts")
        db_rows = {json.loads(r["data"])["token"]: json.loads(r["data"]) for r in cur.fetchall()}
        # Overlay with dirty cache so leaderboard reflects unsaved changes
        with _cache_lock:
            for token, cached in _player_cache.items():
                if token in db_rows:
                    db_rows[token] = cached
        return list(db_rows.values())

    def getSpecifiedValue(self, value_name):
        account = _get_account(self.token)
        self.requested_val = account[value_name] if account else None

    def replaceValue(self, value_name, new_value):
        data = _get_account(self.player.token)
        if data is None:
            return
        data[value_name] = new_value
        _save_account(self.player.token, data)

    # --- Gameroom --- #
    def createGameroomDB(self):
        data = {
            "room_id": self.player.room_id,
            "mapID": self.player.map_id,
        }
        _get_conn().execute(
            "INSERT OR REPLACE INTO gamerooms (room_id, data) VALUES (?, ?)",
            (int(self.player.room_id), json.dumps(data)),
        )

    def loadGameroom(self):
        gameroom_data = _get_gameroom(self.player.room_id)
        if gameroom_data:
            self.mapID = gameroom_data["mapID"]
        else:
            DataBase.replaceValue(self, 'roomID', 0)
            self.player.room_id = 0

    def replaceGameroomValue(self, value_name, new_value, type):
        gameroom_data = _get_gameroom(self.player.room_id)
        if gameroom_data is None:
            DataBase.replaceValue(self, 'room_id', 0)
            return
        if type == "room" or type == "player":
            gameroom_data[str(value_name)] = new_value
            _save_gameroom(self.player.room_id, gameroom_data)
        else:
            _get_conn().execute("DELETE FROM gamerooms WHERE room_id = ?", (int(self.player.room_id),))

    def UpdateGameroomPlayerInfo(self, low_id):
        _get_gameroom(self.player.room_id)

    # --- Club --- #
    def createClub(self, clubid):
        data = {
            "clubID": clubid,
            "name": self.clubName,
            "description": self.clubdescription,
            "region": "RU",
            "badgeID": self.clubbadgeID,
            "type": self.clubtype,
            "trophiesneeded": self.clubtrophiesneeded,
            "trophies": self.player.trophies,
            "members": {
                "totalmembers": 1,
                str(self.player.low_id): self.player.name,
            },
            "chat": {
                "1": {
                    "Event": 2,
                    "Tick": 1,
                    "PlayerID": self.player.low_id,
                    "PlayerName": self.player.name,
                    "PlayerRole": 2,
                    "Message": "Добро пожаловать в клуб!\nВведите /help для списка команд",
                }
            },
        }
        _get_conn().execute(
            "INSERT OR REPLACE INTO clubs (club_id, data) VALUES (?, ?)",
            (int(clubid), json.dumps(data)),
        )

    def CountClub(self, minMembers, maxMembers, clubType, maxListLength):
        self.club_list = []
        self.club_data = []
        self.AllianceCount = 0
        cur = _get_conn().execute("SELECT data FROM clubs")
        for row in cur.fetchall():
            if self.AllianceCount == maxListLength:
                break
            club = json.loads(row["data"])
            member_count = club['members'].get('totalmembers', len(club['members']) - 1)
            if minMembers <= member_count < maxMembers and club['type'] <= clubType:
                self.club_list.append(club['clubID'])
                self.club_data.append(club)
                self.AllianceCount += 1

    def loadClub(self, clubid):
        club_data = _get_club(clubid)
        self.plrids = []
        self.clubName = club_data["name"]
        self.clubdescription = club_data["description"]
        self.clubregion = club_data["region"]
        self.clubbadgeID = club_data["badgeID"]
        self.clubtype = club_data["type"]
        self.clubtrophiesneeded = club_data["trophiesneeded"]
        self.clubtrophies = club_data["trophies"]
        self.clubmembercount = club_data["members"]["totalmembers"]
        for plridentifier, _data in club_data["members"].items():
            if plridentifier != "totalmembers":
                self.plrids.append(int(plridentifier))

    def AddMember(self, AllianceID, PlayerID, PlayerName, Action):
        data = _get_club(AllianceID)
        if data is None:
            return
        if Action == 0:
            _get_conn().execute("DELETE FROM clubs WHERE club_id = ?", (int(AllianceID),))
        elif Action == 1:
            data['members'][str(PlayerID)] = PlayerName
            data['members']['totalmembers'] = data['members'].get('totalmembers', 0) + 1
            _save_club(AllianceID, data)
        elif Action == 2:
            try:
                data['members'].pop(str(PlayerID))
                data['members']['totalmembers'] = max(0, data['members'].get('totalmembers', 1) - 1)
                _save_club(AllianceID, data)
            except Exception:
                pass

    def GetMemberData(self, Low_id):
        try:
            player_data = _get_account_by_lowid(Low_id)
            if player_data:
                self.lowplrid = player_data['lowID']
                self.plrrole = player_data["clubRole"]
                self.plrtrophies = player_data["trophies"]
                self.plrname = player_data["name"]
                self.plricon = player_data["profileIcon"]
                self.plrnamecolor = player_data["namecolor"]
                self.plrexperience = player_data["playerExp"]
            else:
                raise Exception("Player not found")
        except Exception:
            self.lowplrid = 1
            self.plrrole = 2
            self.plrtrophies = 0
            self.plrname = "Bot"
            self.plricon = 1
            self.plrnamecolor = 2
            self.plrexperience = 0

    def replaceClubValue(self, target, inf1, inf2, inf3, inf4):
        club_data = _get_club(target)
        if club_data is None:
            return
        club_data['description'] = inf1
        club_data['badgeID'] = inf2
        club_data['type'] = inf3
        club_data['trophiesneeded'] = inf4
        _save_club(target, club_data)

    def GetmsgCount(self, clubID):
        club_data = _get_club(clubID)
        self.MessageCount = len(club_data['chat']) if club_data else 0

    def Addmsg(self, clubID, event, tick, Low_id, name, role, msg):
        data = _get_club(clubID)
        if data is None:
            return
        tick = len(data['chat']) + 1
        data['chat'][str(tick)] = {
            "Event": event,
            "Tick": tick,
            "PlayerID": Low_id,
            "PlayerName": name,
            "PlayerRole": role,
            "Message": msg,
        }
        _save_club(clubID, data)

    def getRoomMemberData(self, low_id, brawler_id):
        data = _get_account_by_lowid(low_id)
        if data:
            self.rm_name = data['name']
            self.rm_icon = data['profileIcon']
            self.rm_namecolor = data['namecolor']
            brawler_str = str(brawler_id)
            self.rm_brawler_trophies = data['brawlersTrophies'].get(brawler_str, 0)
            self.rm_brawler_trophies_rank = data['brawlersTrophiesForRank'].get(brawler_str, 0)
            self.rm_brawler_level = data['brawlerPowerLevel'].get(brawler_str, 1)
            return True
        return False

    def addFriend(self, my_low_id, friend_low_id):
        for a, b in [(my_low_id, friend_low_id), (friend_low_id, my_low_id)]:
            data = _get_account_by_lowid(a)
            if data is None:
                continue
            friends = data.get("friends", [])
            if b not in friends:
                friends.append(b)
                data["friends"] = friends
                token = data.get("token")
                if token:
                    _save_account(token, data)

    def removeFriend(self, my_low_id, friend_low_id):
        for a, b in [(my_low_id, friend_low_id), (friend_low_id, my_low_id)]:
            data = _get_account_by_lowid(a)
            if data is None:
                continue
            data["friends"] = [f for f in data.get("friends", []) if f != b]
            token = data.get("token")
            if token:
                _save_account(token, data)

    def getFriendData(self, low_id):
        data = _get_account_by_lowid(low_id)
        if data:
            self.f_lowid = data['lowID']
            self.f_name = data['name']
            self.f_trophies = data['trophies']
            self.f_icon = data['profileIcon']
            self.f_namecolor = data['namecolor']
            self.f_exp = data['playerExp']
            return True
        return False
