# v18 Battle Protocol

> Source: C# v27 reference server (ThalesGitHubUser/royale-bs) + existing Python v18 stubs.
> v18 and v27 share many IDs but differ in some packets (notably 20405 vs 20559).

---

## Packet ID Table

| ID    | Direction       | Name                  | Source confirmed?       |
|-------|-----------------|-----------------------|-------------------------|
| 10555 | Client→Server   | ClientInputMessage    | C# MessageFactory.cs    |
| 14102 | Client→Server   | EndClientTurnMessage  | Both                    |
| 14103 | Client→Server   | MatchmakeRequestMessage / OnPlay | Both           |
| 14104 | Client→Server   | StartSpectateMessage  | C# (NOT input!)         |
| 14106 | Client→Server   | CancelMatchmakingMessage | Both                 |
| 14109 | Client→Server   | GoHomeFromOfflinePractise | Both               |
| 14110 | Client→Server   | AskForBattleEndMessage (v18 only) | v18 stub       |
| 14113 | Client→Server   | GetPlayerProfileMessage | Both                  |
| 20405 | Server→Client   | BattleTestMessage (v18) = StartLoadingMessage (v27=20559) | v18 stub |
| 20559 | Server→Client   | StartLoadingMessage (v27) | C# StartLoadingMessage.cs |
| 23456 | Server→Client   | BattleEndMessage / BattleResultShowdownMessage | Both |
| 24109 | Server→Client   | VisionUpdateMessage   | C# VisionUpdateMessage.cs |

---

## StartLoadingMessage / BattleTestMessage (20405 in v18)

Our Python encode (best-effort, matches C# v27 struct adapted for v18):

```
Int(player_count)
Int(own_index)          — index of receiving player in slots array
Int(own_team_index)     — receiving player's team
Int(player_count)       — repeated array header

Per player (C# BattlePlayer.Encode + DisplayData.Encode):
  Int(0)               — account high_id
  Int(low_id)          — account low_id
  VInt(player_index)
  VInt(team_index)     — Showdown: each player has own team
  VInt(0)              — unknown
  Int(0)               — unknown
  ScId(16, brawler_id) — character
  ScId(29, skin_id)    — skin (0=default)
  Boolean(false)
  Boolean(false)
  String(name)
  VInt(100)            — level placeholder
  VInt(28000000)       — profile icon
  VInt(43000000)       — name colour

Footer (C# StartLoadingMessage tail):
  Int(0)               — empty array 1
  Int(0)               — empty array 2
  Int(0)               — random seed
  VInt(GameMode)       — 1=Showdown
  VInt(1)
  VInt(1)
  Boolean(true)
  VInt(0)              — SpectateMode=0
  VInt(0)
  ScId(15, map_id)     — location ID
  Boolean(false)
```

---

## ClientInputMessage (10555, Client→Server)

BitStream encoded (NOT VInt — uses raw bit-packing):

```
ReadPositiveInt(14)   — tick high bits
ReadPositiveInt(10)   — tick sub-field
ReadPositiveInt(13)   — unknown
ReadPositiveInt(10)   — unknown

ReadPositiveInt(5)    — input count (0–31)
For each input (ClientInput.Decode):
  ReadPositiveInt(15) — Index
  ReadPositiveInt(4)  — Type (0=move, 9=emote, etc.)
  ReadInt(15)         — X  (signed)
  ReadInt(15)         — Y  (signed)
  ReadBoolean()       — AutoAttack
  if Type==9: ReadPositiveInt(3)  — emote index
  if AutoAttack && ReadBoolean(): ReadPositiveInt(14) — AutoAttack target global_id
```

> **Note:** This is a BitStream (bit-packed), not standard VInt packets!
> Our relay approach forwards the raw bytes verbatim — no need to decode individual inputs.

---

## VisionUpdateMessage / BattleFrameMessage (24109, Server→Client)

```
VInt(tick)
VInt(handled_inputs)
VInt(0)               — unknown
VInt(viewers)         — spectator count
Boolean(false)        — unknown
Bytes(vision_bitstream) — game state (server-computed in v27)
```

> In our relay approach we skip game-state; we write a simplified frame that just
> carries all relayed input payloads. The client may not accept this — field format
> TBD until v18 client is tested. 24109 is a best-guess.

---

## BattleEndMessage (23456, Server→Client)

Both v18 and v27 use 23456 — confirmed.
Existing `BattleResultShowdownMessage.py` already handles this correctly.

---

## AskForBattleEndMessage (14110, Client→Server, v18 only)

v18-specific: client sends battle results to server after match ends.
Not present in v27 (v27 is server-authoritative).

Per-player decode (9 "bots" after own player):
```
VInt(brawler_csv_id)   e.g. 16
VInt(brawler_id)
VInt(skin_csv_id)      e.g. 29
VInt(skin_id)
VInt(team)             0=blue, 1=red (Showdown: all 0)
VInt(unknown)
String(name)
```

---

## Critical Unknowns (need v18 APK jadx)

1. **Exact bit-field layout of ClientInputMessage (10555) for v18** — C# uses BitStream; v18 may differ.
2. **Whether v18 accepts 24109 for frame relay** — or needs a different packet for input broadcast.
3. **Whether v18 sends 10555 over TCP** — v27 sends it over UDP; v18 (no UDP) may send via TCP or a different ID.
4. **Random seed field usage** — for Showdown power-cube spawn determinism.
