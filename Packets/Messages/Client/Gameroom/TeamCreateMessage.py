from Packets.Messages.Server.Gameroom.TeamGameroomDataMessage import TeamGameroomDataMessage
from Logic.EventSlots import EventSlots
from Logic.Player import Players
import random

from Utils.Reader import BSMessageReader


class TeamCreateMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.mapSlot = self.read_Vint()
        self.player.map_id = self.read_Vint()
        self.roomType = self.read_Vint()
        self.player.brawlerstate = self.read_Vint()

        if self.player.map_id == -64:
            data = EventSlots.loadEvents(self)
            self.player.map_id = data[str(4)]['ID']
        else:
            data = EventSlots.loadEvents(self)
            self.player.map_id = data[str(self.mapSlot - 1)]['ID']

    def process(self):
        # Leave old room if in one
        if self.player.room_id in Players.RoomsDict:
            _leave_room(self.player)

        room_id = random.randint(1, 2147483647)
        self.player.room_id = room_id

        Players.RoomsDict[room_id] = {
            "owner": self.player.low_id,
            "members": [self.player.low_id],
            "mapID": self.player.map_id,
            "csv_id": 15,
            "members_data": {
                self.player.low_id: {
                    "brawler_id": self.player.brawler_id,
                    "isReady": 0,
                    "team": 0,
                    "state": 3,
                }
            }
        }

        TeamGameroomDataMessage(self.client, self.player).send()


def _leave_room(player):
    room_id = player.room_id
    room = Players.RoomsDict.get(room_id)
    if not room:
        return
    if player.low_id in room["members"]:
        room["members"].remove(player.low_id)
        room["members_data"].pop(player.low_id, None)
    if not room["members"]:
        del Players.RoomsDict[room_id]
    elif room["owner"] == player.low_id:
        room["owner"] = room["members"][0]
    player.room_id = 0
