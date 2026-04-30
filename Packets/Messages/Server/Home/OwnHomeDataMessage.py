from Files.CsvLogic.Characters import Characters
from Files.CsvLogic.Skins import Skins
from Files.CsvLogic.Cards import Cards
from datetime import datetime

from Utils.Writer import Writer
from Utils.Helpers import Helpers
from Database.DatabaseManager import DataBase

from Logic.Shop import Shop
from Logic.EventSlots import EventSlots

class OwnHomeDataMessage(Writer):

    def __init__(self, client, player):
        super().__init__(client)
        self.id = 24101
        self.player = player

    def encode(self):
        print("kskd", self.player.namecost)
        #TODO
        # переделать охд ато она от в19
        # исправить вход
        # трофейка
        # переделать скины ну покупать в выборе
        
        DataBase.loadAccount(self)
        

        self.writeVint(0)
        self.writeVint(0)  # Timestamp

        self.writeVint(self.player.trophies)  # Player Trophies
        self.writeVint(self.player.highest_trophies)  # Player Max Reached Trophies

        self.writeVint(0)
        self.writeVint(self.player.trophy_road)  # Trophy Road Reward

        self.writeVint(self.player.player_experience)  # Player exp set to high number because of the name and bot battle level restriction

        self.writeScId(28, self.player.profile_icon)  # Player Icon ID
        self.writeScId(43, self.player.name_color)  # Player Name Color ID

        self.writeVint(0)  # array

        # Selected Skins array
        self.writeVint(len(self.player.brawlers_skins))
        for brawler_id in self.player.brawlers_skins:
            self.writeVint(29)
            self.writeVint(self.player.brawlers_skins[brawler_id])  # skinID

        # Unlocked Skins array
        self.writeVint(len(self.player.UnlockedSkins))
        for skin_id in self.player.UnlockedSkins: # skins_id
            self.writeScId(29, skin_id)

        self.writeVint(0) # Leaderboard Global TID (Asia, Global)
        self.writeVint(0)
        self.writeVint(0)

        self.writeBoolean(False)  # "token limit reached message" if true
        self.writeVint(1)
        self.writeBoolean(True)

        self.writeVint(self.player.tokensdoubler)  # Token doubler ammount
        self.writeVint(Helpers.LeaderboardTimer(self))  # Season End Timer

        self.writeByte(8)  # related to shop token doubler

        self.writeBoolean(False)
        self.writeBoolean(False)
        self.writeBoolean(False)
        
        
        self.writeVint(10)
        self.writeVint(3)
        

        # Shop Offers array
        Shop.encodeShopOffers(self)

        self.writeVint(0)  # array

        self.writeVint(self.player.battle_tokens)
        self.writeVint(0)  # Time till Bonus Tokens (seconds)

        self.writeVint(0)  # array

        self.writeVint(self.player.tickets)  # Tickets
        self.writeVint(0)

        self.writeScId(16, self.player.brawler_id)  # Selected Brawler

        self.writeString(self.player.region)  # Location
        self.writeString("@RoyaleStudio")  # Supported Content Creator

        self.writeVint(3) #Animation Count
        self.writeInt(3)
        self.writeInt(self.player.tokensAnim)
        self.writeInt(4)
        self.writeInt(self.player.trophiesAnim)
        self.writeInt(5)
        self.writeInt(self.player.bigTokensAnim)

        self.player.tokensAnim = 0
        self.player.trophiesAnim = 0
        self.player.bigTokensAnim = 0

        self.writeVint(2019049)

        self.writeVint(100) # Ammount of tokens needed for 1 brawl box

        self.writeVint(10)

        for item in Shop.boxes:
            self.writeVint(item['Cost'])
            self.writeVint(item['Multiplier'])

        self.writeVint(Shop.token_doubler['Cost'])
        self.writeVint(Shop.token_doubler['Amount'])

        self.writeVint(500)
        self.writeVint(50)
        self.writeVint(999900)

        self.writeVint(0)  # array

        self.writeVint(6)  # array

        for i in range(6):
            self.writeVint(i)

        # Logic Events
        EventSlots.offset(self)
        self.writeVint(0)  # array

        # Logic Shop

        self.writeVint(8)
        for i in [20, 35, 75, 140, 290, 480, 800, 1250]:
            self.writeVint(i)

        self.writeVint(8)
        for i in [1, 2, 3, 4, 5, 10, 15, 20]:
            self.writeVint(i)

        self.writeVint(3)
        for i in [10, 30, 80]:  # Tickets price
            self.writeVint(i)

        self.writeVint(3)
        for i in [6, 20, 60]:  # Tickets amount
            self.writeVint(i)

        self.writeVint(len(Shop.gold))
        for item in Shop.gold:
            self.writeVint(item['Cost'])

        self.writeVint(len(Shop.gold))
        for item in Shop.gold:
            self.writeVint(item['Amount'])

        self.writeVint(0)  # Unknown
        self.writeVint(200)  # Max Tokens
        self.writeVint(20)  # Plus Tokens

        self.writeVint(8640)
        self.writeVint(10)
        self.writeVint(5)

        self.writeVint(6)

        self.writeVint(50)
        self.writeVint(604800)

        self.writeBoolean(True)  # Box boolean

        self.writeVint(0)  # array

        self.writeVint(1)  # Menu Theme Array
        self.writeInt(1)
        self.writeInt(self.player.theme_id)

        self.writeInt(self.player.high_id)  # High Id
        self.writeInt(self.player.low_id)  # Low Id
        
        self.writeVint(1) # array Notification
        self.writeVint(81) # Notification ID
        self.writeInt(3) # Notification Index
        self.writeBoolean(self.player.see) # Notification Read
        self.writeInt(0) # Notification Time Ago
        self.writeString(f"Добро пожаловать в <c05f971>R<c0af481>o<c0fef91>y<c14eaa0>a<c19e5b0>l<c1edfbf>e<c0fef91> <c1fe0c0>B<c19e5a0>r<c14ea80>a<c0fef60>w<c0af440>l</c>!\nКупить привилегию VIP TG - <c04fa6f>@<c08f67c>i<c0df18a>n<c11ed97>v<c16e8a5>o<c1ae4b2>k<c1ee0bf>e<c1fe0c0>r<c1ae4a4>9<c16e889>3<c11ed6d>3<c0df152>9</c>\nНовостной <c82fc33>T<c57fa66>e<c2bf799>l<c00f5cc>e<c20f799>g<c40fa66>r<c60fc33>a<c80ff00>m</c> канал: t.me/RoyaleStudio") # Notification Message Entry
        self.writeVint(1)# ot kogo
        # Custom Support Message Notification End
        for x in range(0):
            pass

        self.writeBoolean(False)

        self.writeVint(0)
        self.writeVint(0)

        self.writeVint(self.player.high_id)  # High Id
        self.writeVint(self.player.low_id)  # Low Id

        self.writeVint(self.player.high_id)  # High Id
        self.writeVint(self.player.low_id)  # Low Id

        self.writeVint(self.player.high_id)  # High Id
        self.writeVint(self.player.low_id)  # Low Id

        if self.player.name == "Guest":
            self.writeString("Guest")  # Player Name
            self.writeVint(0)
        else:
            if self.player.vip == 1:
                self.writeString(f"{self.player.name}\nLite")  # Player Name
            elif self.player.vip == 2:
                self.writeString(f"{self.player.name}\nHard")  # Player Name
            elif self.player.vip == 3:
                self.writeString(f"{self.player.name}\nExtreme")  # Player Name
            else:
                self.writeString(f"{self.player.name}")  # Player Name
            self.writeVint(1)

        self.writeString()

        self.writeVint(8)

        # Unlocked Brawlers & Resources array
        self.writeVint(len(self.player.card_unlock_id) + 4)  # count

        index = 0
        for unlock_id in self.player.card_unlock_id:
            self.writeVint(23)
            self.writeVint(unlock_id)
            try:
                self.writeVint(self.player.BrawlersUnlockedState[str(index)])
            except:
                self.writeVint(1)

            index += 1

        self.writeVint(5)  # csv id
        self.writeVint(1)  # resource id
        self.writeVint(self.player.brawl_boxes)  # resource amount

        self.writeVint(5)  # csv id
        self.writeVint(8)  # resource id
        self.writeVint(self.player.gold)  # resource amount

        self.writeVint(5)  # csv id
        self.writeVint(9)  # resource id
        self.writeVint(self.player.big_boxes)  # resource amount

        self.writeVint(23)  # csv id
        self.writeVint(0)  # resource id
        self.writeVint(self.player.star_points)  # resource amount

        # Brawlers Trophies array
        self.writeVint(len(self.player.brawlers_id))  # brawlers count

        for brawler_id in self.player.brawlers_id:
            self.writeScId(16, brawler_id)
            self.writeVint(self.player.brawlers_trophies.get(str(brawler_id), 0))

        # Brawlers Trophies for Rank array
        self.writeVint(len(self.player.brawlers_id))  # brawlers count

        for brawler_id in self.player.brawlers_id:
            self.writeScId(16, brawler_id)
            self.writeVint(self.player.brawlers_trophies_in_rank.get(str(brawler_id), 0))

        self.writeVint(0)  # array

        # Brawlers Upgrade Points array
        self.writeVint(len(self.player.brawlers_id))  # brawlers count

        for brawler_id in self.player.brawlers_id:
            self.writeScId(16, brawler_id)
            self.writeVint(self.player.brawlers_upgradium.get(str(brawler_id), 0))

        # Brawlers Power Level array
        self.writeVint(len(self.player.brawlers_id))  # brawlers count

        for brawler_id in self.player.brawlers_id:
            self.writeScId(16, brawler_id)
            self.writeVint(self.player.Brawler_level.get(str(brawler_id), 1))

        # Gadgets and Star Powers array
        self.writeVint(len(self.player.brawlers_id))  # brawlers count
        for brawler_id in self.player.brawlers_id:
            self.writeScId(16, brawler_id)
            if self.player.Brawler_level.get(str(self.player.brawler_id), 0) == 8:
                self.player.Brawler_starPower[str(self.player.brawler_id)] = 0
            self.writeVint(0)
   
        # Gadgets and Star Powers array
#        spgList = []
#        for id, level in self.player.Brawler_level.items():
#            if level == 8:
#                spg = Cards.get_unlocked_spg(self, int(id))
#                for i in range(len(spg)):
#                    spgList.append(spg[i])

#        self.writeVint(len(self.player.card_skills_id))  # count

#        for skill_id in self.player.card_skills_id:
#            self.writeVint(23)
#            self.writeVint(skill_id)
#            if skill_id in spgList:
#                self.writeVint(1)
#            else:
#                self.writeVint(1)

        # "new" Brawler Tag array
        self.writeVint(len(self.player.brawlers_id))  # brawlers count

        for brawler_id in self.player.brawlers_id:
            self.writeScId(16, brawler_id)
            self.writeVint(self.player.Brawler_newTag.get(str(brawler_id), 0))

        self.writeVint(self.player.gems)  # Player Gems
        self.writeVint(self.player.gems)
        self.writeVint(1)
        self.writeVint(0)
        self.writeVint(0)
        self.writeVint(0)
        self.writeVint(0)
        self.writeVint(0)
        self.writeVint(0)
        self.writeVint(0)
        self.writeVint(0)
        self.writeVint(self.player.tutorial)
        self.writeVint(1585502369)
