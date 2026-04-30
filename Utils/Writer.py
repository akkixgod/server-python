from Utils.Config import Config

packet_settings = Config.GetValue()


class Writer:
    def __init__(self, client, endian: str = 'big'):
        self.client = client
        self.endian = endian
        self.buffer = b''

    def writeInt(self, data, length=4):
        self.buffer += data.to_bytes(length, 'big')

    def writeUInteger(self, integer: int, length: int = 1):
        self.buffer += integer.to_bytes(length, self.endian, signed=False)

    def writeArrayVint(self, data):
        for x in data:
            self.writeVint(x)

    def writeUInt8(self, integer: int):
        self.writeUInteger(integer)

    def writeBoolean(self, boolean: bool):
        if boolean:
            self.writeUInt8(1)
        else:
            self.writeUInt8(0)

    def writeHexa(self, data):
        if data:
            if data.startswith('0x'):
                data = data[2:]

            self.buffer += bytes.fromhex(''.join(data.split()).replace('-', ''))

    def _build_buffer(self):
        self.encode()
        packet = self.buffer
        self.buffer = self.id.to_bytes(2, 'big', signed=True)
        self.writeInt(len(packet), 3)
        self.writeInt16(getattr(self, 'version', 0))
        self.buffer += packet + b'\xff\xff\x00\x00\x00\x00\x00'

    def _log_packet(self):
        if packet_settings["ShowPacketsInLog"]:
            print(self.id, self.__class__.__name__)

    def send(self):
        self._build_buffer()
        self.client.send(self.buffer)
        self._log_packet()

    def sendToAll(self):
        if self.player.club_low_id == 0:
            return
        self._build_buffer()
        clients_snapshot = list(self.player.ClientDict["Clients"].items())
        for client_id, value in clients_snapshot:
            online_player = value.get("Player")
            if online_player and online_player.club_low_id == self.player.club_low_id:
                try:
                    value["SocketInfo"].send(self.buffer)
                except Exception:
                    pass
        self._log_packet()

    def sendToOthers(self):
        if self.player.club_low_id == 0:
            return
        self._build_buffer()
        clients_snapshot = list(self.player.ClientDict["Clients"].items())
        for client_id, value in clients_snapshot:
            if int(client_id) == self.player.low_id:
                continue
            online_player = value.get("Player")
            if online_player and online_player.club_low_id == self.player.club_low_id:
                try:
                    value["SocketInfo"].send(self.buffer)
                except Exception:
                    pass
        self._log_packet()

    def sendToAllInBattle(self, battle_id):
        from Logic.Player import Players
        self._build_buffer()
        session = Players.Battles.get(battle_id)
        if session is None:
            return
        for slot in list(session.slots):
            if slot.socket is not None:
                try:
                    slot.socket.send(self.buffer)
                except Exception:
                    pass
        self._log_packet()

    def sendToAllInRoom(self, room_id):
        from Logic.Player import Players
        self._build_buffer()
        room = Players.RoomsDict.get(room_id, {})
        for low_id in list(room.get("members", [])):
            try:
                self.player.ClientDict["Clients"][str(low_id)]["SocketInfo"].send(self.buffer)
            except Exception:
                pass
        self._log_packet()

    def sendWithLowID(self, low_id):
        try:
            self._build_buffer()
            self.player.ClientDict["Clients"][str(low_id)]["SocketInfo"].send(self.buffer)
        except Exception:
            pass
        self._log_packet()

    def writeVint(self, data, rotate: bool = True):
        final = b''
        if data == 0:
            self.writeByte(0)
        else:
            data = (data << 1) ^ (data >> 31)
            while data:
                b = data & 0x7f

                if data >= 0x80:
                    b |= 0x80
                if rotate:
                    rotate = False
                    lsb = b & 0x1
                    msb = (b & 0x80) >> 7
                    b >>= 1
                    b = b & ~0xC0
                    b = b | (msb << 7) | (lsb << 6)

                final += b.to_bytes(1, 'big')
                data >>= 7
        self.buffer += final

    def writeString(self, string: str = None):
        if string is None:
            self.writeInt((2 ** 32) - 1)
        else:
            encoded = string.encode('utf-8')
            self.writeInt(len(encoded))
            self.buffer += encoded

    def write_string_reference(self, string: str = None):

        encoded = string.encode('utf-8')
        self.writeInt16(0)
        self.writeVint(len(encoded))
        self.buffer += encoded

    def writeByte(self, data):
        self.writeInt(data, 1)

    def writeInt16(self, data):
        self.writeInt(data, 2)

    def writeScId(self, x, y):
        self.writeVint(x)
        self.writeVint(y)
