import logging
import socket
import time
import os
from threading import *
from concurrent.futures import ThreadPoolExecutor

_thread_pool = ThreadPoolExecutor(max_workers=350, thread_name_prefix="client")

# Ensure CWD is the server root so relative paths (GameAssets/, config.json) resolve correctly
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from Logic.Device import Device
from Logic.Player import Players
from Packets.LogicMessageFactory import packets
from Utils.Config import Config
from Utils.Protection import Protection
from Logic.EventRotator import EventRotator
from Logic.Matchmaking import Matchmaker


def _cleanup_player(player):
	low_id_str = str(player.low_id)
	with Server._lock:
		Server.Clients["Clients"].pop(low_id_str, None)
		Server.Clients["ClientCounts"] = len(Server.Clients["Clients"])
	from Database.DatabaseManager import DataBase
	try:
		DataBase.flush_account(getattr(player, 'token', None))
	except Exception:
		pass
	room_id = player.room_id
	if room_id and room_id in Players.RoomsDict:
		room = Players.RoomsDict[room_id]
		if player.low_id in room["members"]:
			room["members"].remove(player.low_id)
		room["members_data"].pop(player.low_id, None)
		if not room["members"]:
			del Players.RoomsDict[room_id]
		elif room["owner"] == player.low_id and room["members"]:
			room["owner"] = room["members"][0]
	battle_id = getattr(player, 'battle_id', None)
	if battle_id and battle_id in Players.Battles:
		Players.Battles[battle_id].handle_disconnect(player.low_id)
	Matchmaker.dequeue(player)

#logging.basicConfig(filename="errors.log", level=logging.INFO, filemode="w")


logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')


def _(*args):
	logging.info(' '.join(str(a) for a in args))


class Server:
	Clients = {"ClientCounts": 0, "Clients": {}}
	ThreadCount = 0
	_lock = Lock()

	def __init__(self, ip: str, port: int):
		self.server = socket.socket()
		self.port = port
		self.ip = ip

	def start(self):
		if not os.path.exists('./config.json'):
			print("Creating config.json...")
			Config.create_config(self)



		EventRotator.start()
		Matchmaker.start()
		self.server.bind((self.ip, self.port))
		_(f'Server started! Ip: {self.ip}, Port: {self.port}')
		while True:
			self.server.listen()
			client, address = self.server.accept()
			ip = address[0]
			if not Protection.check_connection(ip):
				client.close()
				continue
			_(f'New connection! Ip: {ip}')
			_thread_pool.submit(ClientThread(client, address).run_safe)
			Server.ThreadCount += 1


class ClientThread(Thread):
	def __init__(self, client, address):
		super().__init__()
		self.client = client
		self.address = address
		self.client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
		self.device = Device(self.client)
		self.player = Players(self.device)
		self.player.ip = address[0]

	def recvall(self, length: int):
		data = b''
		while len(data) < length:
			chunk = self.client.recv(length - len(data))
			if not chunk:
				raise ConnectionResetError("Socket closed")
			data += chunk
		return data

	def run(self):
		last_packet = time.time()
		ip = self.address[0]
		try:
			while True:
				header = self.recvall(7)
				if len(header) > 0:
					last_packet = time.time()
					packet_id = int.from_bytes(header[:2], 'big')
					length    = int.from_bytes(header[2:5], 'big')

					# --- DDoS: oversized packet ---
					if length > Protection.MAX_PACKET_SIZE:
						print(f"[PROTECTION] Oversized packet ({length} B) from {ip} — disconnecting")
						break

					# --- DDoS: packet rate per connection ---
					if not Protection.check_packet_rate(self.ident, ip):
						break

					data = self.recvall(length)

					if packet_id in packets:
						message = packets[packet_id](self.client, self.player, data)
						message.decode()
						message.process()

						if packet_id == 10101:
							with Server._lock:
								Server.Clients["Clients"][str(self.player.low_id)] = {
									"SocketInfo": self.client,
									"Player": self.player,
								}
								Server.Clients["ClientCounts"] = len(Server.Clients["Clients"])
							self.player.ClientDict = Server.Clients

					else:
						logging.warning(f'Unhandled packet: {packet_id}')

				if time.time() - last_packet > 10:
					logging.info(f"Ip: {ip} disconnected (timeout)")
					_cleanup_player(self.player)
					Protection.cleanup_thread(self.ident)
					self.client.close()
					break
		except (ConnectionAbortedError, ConnectionResetError, TimeoutError):
			logging.info(f"Ip: {ip} disconnected")
			_cleanup_player(self.player)
			Protection.cleanup_thread(self.ident)
			self.client.close()

	def run_safe(self):
		try:
			self.run()
		except Exception as e:
			logging.exception(f"ClientThread crashed: {e}")
			try:
				_cleanup_player(self.player)
			except Exception:
				pass
			try:
				self.client.close()
			except Exception:
				pass


if __name__ == '__main__':
	server = Server('0.0.0.0', 1337)
	server.start()