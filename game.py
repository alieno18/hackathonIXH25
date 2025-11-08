import pygame
import sys
import os
import threading
import json

from marketplace import XRPLNFTMarketplace
from utils import create_testnet_wallet, authenticate
from protocol import give_character_to_user, get_xrp_balance


pygame.init()

# ------------------------------------------------
# CONFIG
# ------------------------------------------------
WIDTH, HEIGHT = 1024, 1024
PLAYER_SPEED = 4

MAP_FILE = "obj/mappa.png"
MENU_MAP_FILE = "obj/background.jpeg"
MENU2_MAP_FILE = "obj/background2.jpeg"
MERCATO_MAP_FILE = "obj/mercato.jpeg"
FABBRO1_IMG = "obj/fabbro1.png"
FABBRO2_IMG = "obj/fabbro2.png"
PLAYER_SPRITES = "obj/eroe_sprites.png"
PLAYER_SWORD_SPRITES = "obj/eroe_spada_sprites.png"
PLAYER_SWORD_ATTACK_SPRITES = "obj/eroe_spada_attack.png"
DRAGON_SPRITES = "obj/drago_sprites.png"
DRAGON_DEAD_IMG = "obj/drago_morto.png"
ENEMY_IMG = "obj/enemy.png"
ENEMY_DEAD_IMG = "obj/enemy_dead.png"
PLAYER_PUNCH = "obj/eroe_pugno.png"
SWORD_IMG = "obj/sword.png"

PUNCH_DURATION = 200
SWORD_DROP_DELAY = 400
EQUIP_DURATION = 250
SWORD_ATTACK_HOLD = 350

DRAGON_HITS_TO_DIE = 5

WINDOW = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Dungeon with sword")


# ------------------------------------------------
#  Marketplace config
# ------------------------------------------------

testnet_url = "https://s.devnet.rippletest.net:51234/"
_marketplace = None
_dev_wallet = None
_user_wallet = None
marketplace_nfts = None
marketplace_loading = False
marketplace_error = None
marketplace_scroll = 0
marketplace_selected = None
marketplace_item_rects = []
connecting_loading = False
connecting_error = None
minting_loading = False
minting_error = None
minting_message = None
minting_display_start = 0

def get_marketplace():
    global _marketplace
    if _marketplace is None:
        try:
            _marketplace = XRPLNFTMarketplace(testnet_url)
        except Exception as e:
            print("Failed to initialize XRPL marketplace:", e)
            _marketplace = None
    return _marketplace

def get_dev_wallet():
    global _dev_wallet
    if _dev_wallet is None:
        marketplace = get_marketplace()
        if marketplace is not None:
            try:
                _dev_wallet = create_testnet_wallet(marketplace.client)
            except Exception as e:
                print("Failed to create testnet wallet:", e)
                _dev_wallet = None
    return _dev_wallet

def get_user_wallet():
    global _user_wallet
    if _user_wallet is None:
        marketplace = get_marketplace()
        if marketplace is not None:
            try:
                _user_wallet = create_testnet_wallet(marketplace.client)     
            except Exception as e:
                print("Failed to initialize Application:", e)
                _user_wallet = None
    return _user_wallet


# ------------------------------------------------
# Pygame
# ------------------------------------------------

clock = pygame.time.Clock()

# ------------------------------------------------
# LOAD BACKGROUND
# ------------------------------------------------
try:
    background = pygame.image.load(MAP_FILE).convert()
    background = pygame.transform.scale(background, (WIDTH, HEIGHT))
except:
    background = pygame.Surface((WIDTH, HEIGHT))
    background.fill((30, 30, 30))

# menu-only background (falls back to `background` if missing)
try:
    menu_background = pygame.image.load(MENU_MAP_FILE).convert()
    menu_background = pygame.transform.scale(menu_background, (WIDTH, HEIGHT))
except:
    menu_background = background

# second menu/background used for the connected menu
try:
    menu_background2 = pygame.image.load(MENU2_MAP_FILE).convert()
    menu_background2 = pygame.transform.scale(menu_background2, (WIDTH, HEIGHT))
except:
    menu_background2 = menu_background

# marketplace background (falls back to menu_background2 if missing)
try:
    marketplace_background = pygame.image.load(MERCATO_MAP_FILE).convert()
    marketplace_background = pygame.transform.scale(marketplace_background, (WIDTH, HEIGHT))
except:
    marketplace_background = menu_background2

# connecting animation frames (fabbro)
connecting_frames = []
connecting_anim_speed = 300  # ms per frame
try:
    if os.path.exists(FABBRO1_IMG):
        img = pygame.image.load(FABBRO1_IMG).convert_alpha()
        img = pygame.transform.scale(img, (160, 160))
        connecting_frames.append(img)
    if os.path.exists(FABBRO2_IMG):
        img = pygame.image.load(FABBRO2_IMG).convert_alpha()
        img = pygame.transform.scale(img, (160, 160))
        connecting_frames.append(img)
except Exception:
    connecting_frames = []

# ------------------------------------------------
# GAME STATE
# ------------------------------------------------
# "menu" -> show start screen
# "game" -> actual game loop
game_state = "menu"

# button for menu
BUTTON_WIDTH, BUTTON_HEIGHT = 260, 80
button_rect = pygame.Rect(0, 0, BUTTON_WIDTH, BUTTON_HEIGHT)
# place CONNECT above the title (above the menu image text)
button_rect.center = (WIDTH // 2, HEIGHT // 2 - 220)

# connected menu buttons (shown after CONNECT)
PLAY_BUTTON_RECT = pygame.Rect(0, 0, BUTTON_WIDTH, BUTTON_HEIGHT)
MINT_BUTTON_RECT = pygame.Rect(0, 0, BUTTON_WIDTH, BUTTON_HEIGHT)
MARKET_BUTTON_RECT = pygame.Rect(0, 0, BUTTON_WIDTH, BUTTON_HEIGHT)
# place them vertically stacked, centered with larger gaps
PLAY_BUTTON_RECT.center = (WIDTH // 2, HEIGHT // 2 - 160)
MINT_BUTTON_RECT.center = (WIDTH // 2, HEIGHT // 2 + 0)
MARKET_BUTTON_RECT.center = (WIDTH // 2, HEIGHT // 2 + 160)

title_font = pygame.font.SysFont("timesnewroman", 64, bold=True)
button_font = pygame.font.SysFont("freesansbold", 40, bold=True)
overlay_font = pygame.font.SysFont("verdana", 20)


balance_font = pygame.font.SysFont("verdana", 28, bold=True)

def get_user_xrp_balance():
    """Get the current user's XRP balance"""
    marketplace = get_marketplace()
    user = get_user_wallet()
    if marketplace is None or user is None:
        return None
    try:
        return get_xrp_balance(marketplace.client, user.address)
    except Exception as e:
        print("Failed to get XRP balance:", e)
        return None

def draw_xrp_balance():
    """Draw the XRP balance in the top right corner"""
    balance = get_user_xrp_balance()
    if balance is not None:
        balance_text = f"XRP: {balance:.2f}"
        # Position in top right with padding
        pos = (WIDTH - 20, 20)
        draw_text_with_outline(WINDOW, balance_text, balance_font, pos, (255, 215, 0), outline_color=(8,8,8), outline_width=2, right_align=True)

def draw_text_with_outline(surface, text, font, pos, color, outline_color=(0,0,0), outline_width=2, center=True, right_align=False):
    """Render text with a simple outline by drawing the text multiple times offset.
    surface: destination surface
    text: string
    font: pygame Font
    pos: tuple (x,y) center or topleft depending on center and right_align flags
    color: main text color
    outline_color: color of outline/shadow
    outline_width: pixel offset for outline
    center: if True and right_align is False, pos is center
    right_align: if True, pos is top right (overrides center)
    """
    # render main and outline surfaces
    txt_surf = font.render(text, True, color)
    outline_surf = font.render(text, True, outline_color)

    if right_align:
        txt_rect = txt_surf.get_rect(topright=pos)
    elif center:
        txt_rect = txt_surf.get_rect(center=pos)
        # draw outline in 8 directions
        for dx in (-outline_width, 0, outline_width):
            for dy in (-outline_width, 0, outline_width):
                if dx == 0 and dy == 0:
                    continue
                r = outline_surf.get_rect(center=(pos[0] + dx, pos[1] + dy))
                surface.blit(outline_surf, r)
        surface.blit(txt_surf, txt_rect)
        return txt_rect
    else:
        txt_rect = txt_surf.get_rect(topleft=pos)
        for dx in (-outline_width, 0, outline_width):
            for dy in (-outline_width, 0, outline_width):
                if dx == 0 and dy == 0:
                    continue
                r = outline_surf.get_rect(topleft=(pos[0] + dx, pos[1] + dy))
                surface.blit(outline_surf, r)
        surface.blit(txt_surf, txt_rect)
        return txt_rect

# ------------------------------------------------
# WALLS (your big list stays the same)
# ------------------------------------------------
walls = [
    pygame.Rect(544, 448, 16, 16),
    pygame.Rect(560, 480, 16, 16),
    pygame.Rect(544, 480, 16, 16),
    pygame.Rect(544, 464, 16, 16),
    pygame.Rect(560, 464, 16, 16),
    pygame.Rect(576, 480, 16, 16),
    pygame.Rect(592, 480, 16, 16),
    pygame.Rect(608, 480, 16, 16),
    pygame.Rect(624, 480, 16, 16),
    pygame.Rect(624, 448, 16, 16),
    pygame.Rect(624, 464, 16, 16),
    pygame.Rect(624, 432, 16, 16),
    pygame.Rect(624, 400, 16, 16),
    pygame.Rect(624, 416, 16, 16),
    pygame.Rect(624, 384, 16, 16),
    pygame.Rect(640, 384, 16, 16),
    pygame.Rect(640, 368, 16, 16),
    pygame.Rect(640, 352, 16, 16),
    pygame.Rect(640, 336, 16, 16),
    pygame.Rect(656, 336, 16, 16),
    pygame.Rect(656, 320, 16, 16),
    pygame.Rect(672, 320, 16, 16),
    pygame.Rect(672, 304, 16, 16),
    pygame.Rect(688, 288, 16, 16),
    pygame.Rect(704, 272, 16, 16),
    pygame.Rect(720, 256, 16, 16),
    pygame.Rect(736, 256, 16, 16),
    pygame.Rect(768, 256, 16, 16),
    pygame.Rect(752, 256, 16, 16),
    pygame.Rect(784, 256, 16, 16),
    pygame.Rect(816, 256, 16, 16),
    pygame.Rect(800, 256, 16, 16),
    pygame.Rect(832, 256, 16, 16),
    pygame.Rect(864, 256, 16, 16),
    pygame.Rect(848, 256, 16, 16),
    pygame.Rect(896, 256, 16, 16),
    pygame.Rect(880, 256, 16, 16),
    pygame.Rect(912, 256, 16, 16),
    pygame.Rect(928, 272, 16, 16),
    pygame.Rect(944, 288, 16, 16),
    pygame.Rect(960, 304, 16, 16),
    pygame.Rect(976, 320, 16, 16),
    pygame.Rect(992, 336, 16, 16),
    pygame.Rect(992, 352, 16, 16),
    pygame.Rect(992, 368, 16, 16),
    pygame.Rect(992, 384, 16, 16),
    pygame.Rect(1008, 400, 16, 16),
    pygame.Rect(1008, 416, 16, 16),
    pygame.Rect(1008, 432, 16, 16),
    pygame.Rect(1008, 448, 16, 16),
    pygame.Rect(1008, 464, 16, 16),
    pygame.Rect(1008, 496, 16, 16),
    pygame.Rect(1008, 480, 16, 16),
    pygame.Rect(1008, 528, 16, 16),
    pygame.Rect(1008, 512, 16, 16),
    pygame.Rect(1008, 544, 16, 16),
    pygame.Rect(992, 560, 16, 16),
    pygame.Rect(976, 576, 16, 16),
    pygame.Rect(960, 592, 16, 16),
    pygame.Rect(944, 608, 16, 16),
    pygame.Rect(928, 624, 16, 16),
    pygame.Rect(912, 640, 16, 16),
    pygame.Rect(896, 640, 16, 16),
    pygame.Rect(880, 656, 16, 16),
    pygame.Rect(864, 656, 16, 16),
    pygame.Rect(832, 656, 16, 16),
    pygame.Rect(848, 656, 16, 16),
    pygame.Rect(800, 656, 16, 16),
    pygame.Rect(816, 656, 16, 16),
    pygame.Rect(784, 656, 16, 16),
    pygame.Rect(752, 656, 16, 16),
    pygame.Rect(768, 656, 16, 16),
    pygame.Rect(720, 640, 16, 16),
    pygame.Rect(736, 640, 16, 16),
    pygame.Rect(720, 624, 16, 16),
    pygame.Rect(704, 608, 16, 16),
    pygame.Rect(688, 592, 16, 16),
    pygame.Rect(672, 576, 16, 16),
    pygame.Rect(656, 560, 16, 16),
    pygame.Rect(624, 560, 16, 16),
    pygame.Rect(640, 560, 16, 16),
    pygame.Rect(608, 560, 16, 16),
    pygame.Rect(592, 560, 16, 16),
    pygame.Rect(576, 560, 16, 16),
    pygame.Rect(560, 560, 16, 16),
    pygame.Rect(544, 560, 16, 16),
    pygame.Rect(528, 560, 16, 16),
    pygame.Rect(528, 576, 16, 16),
    pygame.Rect(528, 608, 16, 16),
    pygame.Rect(528, 592, 16, 16),
    pygame.Rect(528, 656, 16, 16),
    pygame.Rect(528, 624, 16, 16),
    pygame.Rect(528, 640, 16, 16),
    pygame.Rect(528, 672, 16, 16),
    pygame.Rect(528, 688, 16, 16),
    pygame.Rect(528, 704, 16, 16),
    pygame.Rect(528, 736, 16, 16),
    pygame.Rect(528, 720, 16, 16),
    pygame.Rect(528, 752, 16, 16),
    pygame.Rect(528, 768, 16, 16),
    pygame.Rect(528, 784, 16, 16),
    pygame.Rect(528, 800, 16, 16),
    pygame.Rect(496, 800, 16, 16),
    pygame.Rect(512, 800, 16, 16),
    pygame.Rect(480, 800, 16, 16),
    pygame.Rect(448, 800, 16, 16),
    pygame.Rect(464, 800, 16, 16),
    pygame.Rect(432, 800, 16, 16),
    pygame.Rect(416, 800, 16, 16),
    pygame.Rect(400, 800, 16, 16),
    pygame.Rect(384, 800, 16, 16),
    pygame.Rect(368, 800, 16, 16),
    pygame.Rect(336, 800, 16, 16),
    pygame.Rect(352, 800, 16, 16),
    pygame.Rect(320, 800, 16, 16),
    pygame.Rect(304, 800, 16, 16),
    pygame.Rect(288, 800, 16, 16),
    pygame.Rect(272, 800, 16, 16),
    pygame.Rect(272, 784, 16, 16),
    pygame.Rect(288, 784, 16, 16),
    pygame.Rect(288, 768, 16, 16),
    pygame.Rect(272, 768, 16, 16),
    pygame.Rect(272, 752, 16, 16),
    pygame.Rect(272, 736, 16, 16),
    pygame.Rect(272, 704, 16, 16),
    pygame.Rect(272, 720, 16, 16),
    pygame.Rect(272, 688, 16, 16),
    pygame.Rect(272, 672, 16, 16),
    pygame.Rect(272, 656, 16, 16),
    pygame.Rect(272, 624, 16, 16),
    pygame.Rect(272, 608, 16, 16),
    pygame.Rect(272, 592, 16, 16),
    pygame.Rect(256, 592, 16, 16),
    pygame.Rect(240, 592, 16, 16),
    pygame.Rect(224, 592, 16, 16),
    pygame.Rect(208, 592, 16, 16),
    pygame.Rect(192, 592, 16, 16),
    pygame.Rect(192, 576, 16, 16),
    pygame.Rect(192, 560, 16, 16),
    pygame.Rect(272, 640, 16, 16),
    pygame.Rect(288, 736, 16, 16),
    pygame.Rect(288, 752, 16, 16),
    pygame.Rect(288, 720, 16, 16),
    pygame.Rect(288, 704, 16, 16),
    pygame.Rect(288, 688, 16, 16),
    pygame.Rect(288, 672, 16, 16),
    pygame.Rect(288, 640, 16, 16),
    pygame.Rect(288, 656, 16, 16),
    pygame.Rect(288, 608, 16, 16),
    pygame.Rect(288, 624, 16, 16),
    pygame.Rect(288, 592, 16, 16),
    pygame.Rect(256, 816, 16, 16),
    pygame.Rect(256, 800, 16, 16),
    pygame.Rect(240, 800, 16, 16),
    pygame.Rect(224, 800, 16, 16),
    pygame.Rect(208, 800, 16, 16),
    pygame.Rect(192, 800, 16, 16),
    pygame.Rect(176, 800, 16, 16),
    pygame.Rect(160, 800, 16, 16),
    pygame.Rect(144, 800, 16, 16),
    pygame.Rect(128, 800, 16, 16),
    pygame.Rect(112, 800, 16, 16),
    pygame.Rect(96, 800, 16, 16),
    pygame.Rect(64, 800, 16, 16),
    pygame.Rect(80, 800, 16, 16),
    pygame.Rect(64, 768, 16, 16),
    pygame.Rect(64, 784, 16, 16),
    pygame.Rect(64, 752, 16, 16),
    pygame.Rect(64, 736, 16, 16),
    pygame.Rect(64, 720, 16, 16),
    pygame.Rect(64, 704, 16, 16),
    pygame.Rect(64, 688, 16, 16),
    pygame.Rect(64, 672, 16, 16),
    pygame.Rect(64, 656, 16, 16),
    pygame.Rect(64, 640, 16, 16),
    pygame.Rect(64, 624, 16, 16),
    pygame.Rect(64, 608, 16, 16),
    pygame.Rect(64, 592, 16, 16),
    pygame.Rect(64, 576, 16, 16),
    pygame.Rect(64, 544, 16, 16),
    pygame.Rect(64, 560, 16, 16),
    pygame.Rect(64, 528, 16, 16),
    pygame.Rect(64, 512, 16, 16),
    pygame.Rect(64, 480, 16, 16),
    pygame.Rect(64, 496, 16, 16),
    pygame.Rect(64, 464, 16, 16),
    pygame.Rect(64, 448, 16, 16),
    pygame.Rect(80, 448, 16, 16),
    pygame.Rect(96, 448, 16, 16),
    pygame.Rect(112, 448, 16, 16),
    pygame.Rect(128, 448, 16, 16),
    pygame.Rect(144, 448, 16, 16),
    pygame.Rect(160, 448, 16, 16),
    pygame.Rect(176, 448, 16, 16),
    pygame.Rect(176, 416, 16, 16),
    pygame.Rect(176, 432, 16, 16),
    pygame.Rect(176, 400, 16, 16),
    pygame.Rect(176, 384, 16, 16),
    pygame.Rect(176, 352, 16, 16),
    pygame.Rect(176, 368, 16, 16),
    pygame.Rect(176, 336, 16, 16),
    pygame.Rect(176, 320, 16, 16),
    pygame.Rect(64, 432, 16, 16),
    pygame.Rect(64, 400, 16, 16),
    pygame.Rect(64, 416, 16, 16),
    pygame.Rect(64, 384, 16, 16),
    pygame.Rect(64, 368, 16, 16),
    pygame.Rect(64, 352, 16, 16),
    pygame.Rect(64, 320, 16, 16),
    pygame.Rect(64, 336, 16, 16),
    pygame.Rect(64, 304, 16, 16),
    pygame.Rect(64, 288, 16, 16),
    pygame.Rect(64, 272, 16, 16),
    pygame.Rect(64, 256, 16, 16),
    pygame.Rect(64, 240, 16, 16),
    pygame.Rect(64, 224, 16, 16),
    pygame.Rect(64, 208, 16, 16),
    pygame.Rect(96, 208, 16, 16),
    pygame.Rect(80, 208, 16, 16),
    pygame.Rect(112, 208, 16, 16),
    pygame.Rect(128, 208, 16, 16),
    pygame.Rect(144, 208, 16, 16),
    pygame.Rect(160, 208, 16, 16),
    pygame.Rect(192, 208, 16, 16),
    pygame.Rect(176, 208, 16, 16),
    pygame.Rect(208, 208, 16, 16),
    pygame.Rect(224, 208, 16, 16),
    pygame.Rect(256, 208, 16, 16),
    pygame.Rect(240, 208, 16, 16),
    pygame.Rect(272, 208, 16, 16),
    pygame.Rect(288, 208, 16, 16),
    pygame.Rect(304, 208, 16, 16),
    pygame.Rect(320, 208, 16, 16),
    pygame.Rect(352, 208, 16, 16),
    pygame.Rect(336, 208, 16, 16),
    pygame.Rect(368, 208, 16, 16),
    pygame.Rect(384, 208, 16, 16),
    pygame.Rect(400, 208, 16, 16),
    pygame.Rect(416, 208, 16, 16),
    pygame.Rect(448, 208, 16, 16),
    pygame.Rect(432, 208, 16, 16),
    pygame.Rect(464, 208, 16, 16),
    pygame.Rect(480, 208, 16, 16),
    pygame.Rect(512, 208, 16, 16),
    pygame.Rect(496, 208, 16, 16),
    pygame.Rect(544, 208, 16, 16),
    pygame.Rect(528, 208, 16, 16),
    pygame.Rect(528, 224, 16, 16),
    pygame.Rect(528, 240, 16, 16),
    pygame.Rect(528, 256, 16, 16),
    pygame.Rect(528, 288, 16, 16),
    pygame.Rect(528, 272, 16, 16),
    pygame.Rect(528, 304, 16, 16),
    pygame.Rect(528, 336, 16, 16),
    pygame.Rect(528, 320, 16, 16),
    pygame.Rect(528, 352, 16, 16),
    pygame.Rect(528, 368, 16, 16),
    pygame.Rect(528, 384, 16, 16),
    pygame.Rect(528, 416, 16, 16),
    pygame.Rect(528, 400, 16, 16),
    pygame.Rect(528, 448, 16, 16),
    pygame.Rect(528, 432, 16, 16),
    pygame.Rect(512, 448, 16, 16),
    pygame.Rect(496, 448, 16, 16),
    pygame.Rect(480, 448, 16, 16),
    pygame.Rect(464, 448, 16, 16),
    pygame.Rect(448, 448, 16, 16),
    pygame.Rect(416, 448, 16, 16),
    pygame.Rect(432, 448, 16, 16),
    pygame.Rect(416, 464, 16, 16),
    pygame.Rect(432, 464, 16, 16),
    pygame.Rect(432, 496, 16, 16),
    pygame.Rect(416, 480, 16, 16),
    pygame.Rect(432, 480, 16, 16),
    pygame.Rect(400, 480, 16, 16),
    pygame.Rect(384, 480, 16, 16),
    pygame.Rect(384, 464, 16, 16),
    pygame.Rect(384, 448, 16, 16),
    pygame.Rect(384, 416, 16, 16),
    pygame.Rect(384, 432, 16, 16),
    pygame.Rect(400, 416, 16, 16),
    pygame.Rect(416, 416, 16, 16),
    pygame.Rect(416, 432, 16, 16),
    pygame.Rect(416, 400, 16, 16),
    pygame.Rect(400, 400, 16, 16),
    pygame.Rect(400, 384, 16, 16),
    pygame.Rect(416, 352, 16, 16),
    pygame.Rect(400, 352, 16, 16),
    pygame.Rect(400, 336, 16, 16),
    pygame.Rect(400, 320, 16, 16),
    pygame.Rect(416, 320, 16, 16),
    pygame.Rect(416, 336, 16, 16),
    pygame.Rect(416, 384, 16, 16),
    pygame.Rect(416, 368, 16, 16),
    pygame.Rect(400, 368, 16, 16),
    pygame.Rect(384, 496, 16, 16),
    pygame.Rect(384, 512, 16, 16),
    pygame.Rect(384, 528, 16, 16),
    pygame.Rect(384, 544, 16, 16),
    pygame.Rect(384, 576, 16, 16),
    pygame.Rect(384, 560, 16, 16),
    pygame.Rect(416, 496, 16, 16),
    pygame.Rect(400, 496, 16, 16),
    pygame.Rect(432, 512, 16, 16),
    pygame.Rect(416, 512, 16, 16),
    pygame.Rect(416, 528, 16, 16),
    pygame.Rect(432, 528, 16, 16),
    pygame.Rect(432, 544, 16, 16),
    pygame.Rect(416, 544, 16, 16),
    pygame.Rect(416, 560, 16, 16),
    pygame.Rect(432, 560, 16, 16),
    pygame.Rect(384, 592, 16, 16),
    pygame.Rect(384, 608, 16, 16),
    pygame.Rect(384, 640, 16, 16),
    pygame.Rect(384, 624, 16, 16),
    pygame.Rect(384, 656, 16, 16),
    pygame.Rect(384, 672, 16, 16),
    pygame.Rect(384, 688, 16, 16),
]

def collides_with_walls(rect):
    for w in walls:
        if rect.colliderect(w):
            return True
    return False

# ------------------------------------------------
# UTILS
# ------------------------------------------------
def load_frames_from_spritesheet(path, cols, rows, scale=None):
    sheet = pygame.image.load(path).convert_alpha()
    sw, sh = sheet.get_size()
    frame_w = sw // cols
    frame_h = sh // rows
    frames = []
    for r in range(rows):
        for c in range(cols):
            rect = pygame.Rect(c * frame_w, r * frame_h, frame_w, frame_h)
            frame = sheet.subsurface(rect)
            if scale:
                frame = pygame.transform.scale(frame, scale)
            frames.append(frame)
    return frames

# ------------------------------------------------
# LOAD PLAYER SPRITES
# ------------------------------------------------
player_frames_no_sword = load_frames_from_spritesheet(
    PLAYER_SPRITES, cols=3, rows=2, scale=(80, 80)
)
player_frames_sword = load_frames_from_spritesheet(
    PLAYER_SWORD_SPRITES, cols=3, rows=2, scale=(80, 80)
)

if os.path.exists(PLAYER_SWORD_ATTACK_SPRITES):
    sword_attack_frames = load_frames_from_spritesheet(
        PLAYER_SWORD_ATTACK_SPRITES, cols=2, rows=1, scale=(150, 90)
    )
else:
    sword_attack_frames = []

# punch
try:
    punch_frame = pygame.image.load(PLAYER_PUNCH).convert_alpha()
    punch_frame = pygame.transform.scale(punch_frame, (110, 80))
except:
    punch_frame = pygame.Surface((110, 80), pygame.SRCALPHA)
    pygame.draw.rect(punch_frame, (255, 0, 0), (0, 0, 110, 80), 2)


# player state
player_has_sword = False
player_equipping = False
player_equip_start = 0

player_frame_index = 0
player_frame_timer = 0
player_frame_speed = 0.14

punching = False
punch_start_time = 0

sword_attacking = False
sword_attack_index = 0
sword_attack_timer = 0
sword_attack_has_hit = False
sword_attack_hold_start = 0

# ------------------------------------------------
# DRAGON
# ------------------------------------------------
try:
    dragon_frames = load_frames_from_spritesheet(DRAGON_SPRITES, cols=3, rows=3, scale=(220, 220))
except:
    dragon_frames = [pygame.Surface((220, 220))]

DRAGON_POS = (720, 340)
dragon_draw_rect = dragon_frames[0].get_rect(topleft=DRAGON_POS)
dragon_hitbox = pygame.Rect(0, 0, 160, 140)
dragon_hitbox.center = dragon_draw_rect.center

dragon_hp = DRAGON_HITS_TO_DIE
dragon_alive = True

if os.path.exists(DRAGON_DEAD_IMG):
    dragon_dead_img = pygame.image.load(DRAGON_DEAD_IMG).convert_alpha()
    dragon_dead_img = pygame.transform.scale(dragon_dead_img, (220, 220))
else:
    dragon_dead_img = pygame.Surface((220, 220), pygame.SRCALPHA)
    pygame.draw.circle(dragon_dead_img, (150, 0, 0), (110, 110), 80, 3)

dragon_frame_index = 0
dragon_frame_timer = 0
dragon_frame_speed = 0.12

# ------------------------------------------------
# ENEMY
# ------------------------------------------------
try:
    enemy_img = pygame.image.load(ENEMY_IMG).convert_alpha()
    enemy_img = pygame.transform.scale(enemy_img, (100, 100))
except:
    enemy_img = pygame.Surface((100, 100), pygame.SRCALPHA)
    enemy_img.fill((128, 0, 128))

enemy_dead_img = None
if os.path.exists(ENEMY_DEAD_IMG):
    enemy_dead_img = pygame.image.load(ENEMY_DEAD_IMG).convert_alpha()
    enemy_dead_img = pygame.transform.scale(enemy_dead_img, (100, 100))

enemy_draw_rect = enemy_img.get_rect(topleft=(180, 710))
enemy_hitbox = pygame.Rect(0, 0, 70, 70)
enemy_hitbox.center = enemy_draw_rect.center

enemy_hp = 2
enemy_alive = True
enemy_death_time = None

# ------------------------------------------------
# DROPPED SWORD
# ------------------------------------------------
dropped_sword_img = None
dropped_sword_rect = None
dropped_sword_visible = False

if os.path.exists(SWORD_IMG):
    dropped_sword_img = pygame.image.load(SWORD_IMG).convert_alpha()
    dropped_sword_img = pygame.transform.scale(dropped_sword_img, (50, 120))

# ------------------------------------------------
# PLAYER SPAWN
# ------------------------------------------------
def inner_rect_from_walls(walls, margin):
    if not walls:
        return pygame.Rect(0, 0, WIDTH, HEIGHT)
    xs = [w.x for w in walls]
    ys = [w.y for w in walls]
    ws = [w.width for w in walls]
    hs = [w.height for w in walls]

    min_x = min(xs)
    min_y = min(ys)
    max_x = max(x + w for x, w in zip(xs, ws))
    max_y = max(y + h for y, h in zip(ys, hs))

    return pygame.Rect(
        min_x + margin,
        min_y + margin,
        (max_x - min_x) - 2 * margin,
        (max_y - min_y) - 2 * margin
    )

def find_free_pos_inside(walls, player_size):
    pw, ph = player_size
    margin = max(pw, ph) // 2
    inner_rect = inner_rect_from_walls(walls, margin)
    hit_w = int(pw * 0.7)
    hit_h = int(ph * 0.7)

    for y in range(inner_rect.top, inner_rect.bottom - hit_h, 8):
        for x in range(inner_rect.left, inner_rect.right - hit_w, 8):
            tmp = pygame.Rect(x, y, hit_w, hit_h)
            if not collides_with_walls(tmp):
                return tmp

    return pygame.Rect(inner_rect.centerx - hit_w // 2, inner_rect.centery - hit_h // 2, hit_w, hit_h)

player_rect = find_free_pos_inside(walls, player_frames_no_sword[0].get_size())

# ------------------------------------------------
# DRAWING HELPERS
# ------------------------------------------------
def draw_menu():
    # background themed with your map (dark, stony)
    WINDOW.blit(menu_background, (0, 0))


    # title with styled outline and warm gold color
    draw_text_with_outline(WINDOW, "", title_font, (WIDTH // 2, HEIGHT // 2 - 140), (255, 215, 0), outline_color=(10,10,10), outline_width=2)

    # textured button: copy the same area from the menu background so the
    # button visually matches the background
    try:
        btn_surf = menu_background.subsurface(button_rect).copy()
    except Exception:
        btn_surf = pygame.Surface((BUTTON_WIDTH, BUTTON_HEIGHT))
        btn_surf.fill((0, 0, 0))
    # add mild dark overlay for legibility
    overlay_btn = pygame.Surface((BUTTON_WIDTH, BUTTON_HEIGHT), pygame.SRCALPHA)
    overlay_btn.fill((0, 0, 0, 80))
    btn_surf.blit(overlay_btn, (0, 0))
    WINDOW.blit(btn_surf, button_rect.topleft)
    pygame.draw.rect(WINDOW, (200, 50, 50), button_rect, 3, border_radius=14)
    # styled button text (gold with dark outline)
    draw_text_with_outline(WINDOW, "CONNECT", button_font, button_rect.center, (255, 215, 0), outline_color=(8,8,8), outline_width=2)

def draw_connected_menu():
    # same background, but use the connected-menu specific background (background2)
    WINDOW.blit(menu_background2, (0, 0))

    # Draw XRP balance
    draw_xrp_balance()

    # connected menu title
    draw_text_with_outline(WINDOW, "", title_font, (WIDTH // 2, HEIGHT // 2 - 140), (255, 215, 0), outline_color=(10,10,10), outline_width=2)
    # draw textured buttons (copy regions from menu background to match style)
    for rect, label in (
        (PLAY_BUTTON_RECT, "PLAY"),
        (MINT_BUTTON_RECT, "MINT CHARACTER"),
        (MARKET_BUTTON_RECT, "MARKETPLACE"),
    ):
        try:
            # sample the connected-menu background so the button texture
            # matches the currently-displayed `menu_background2`
            bsurf = menu_background2.subsurface(rect).copy()
        except Exception:
            bsurf = pygame.Surface((rect.width, rect.height))
            bsurf.fill((0, 0, 0))
        # mild translucent overlay for better contrast
        ov = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 90))
        bsurf.blit(ov, (0, 0))
        WINDOW.blit(bsurf, rect.topleft)
        pygame.draw.rect(WINDOW, (200, 50, 50), rect, 3, border_radius=14)
        # styled label text
        draw_text_with_outline(WINDOW, label, button_font, rect.center, (255, 215, 0), outline_color=(8,8,8), outline_width=2)



def mint_nft_button_handler():
    # Start minting in a background thread and show a loading screen
    global minting_loading, minting_error, minting_message, minting_display_start
    minting_loading = True
    minting_error = None
    minting_message = None

    def _mint():
        global minting_loading, minting_error, minting_message, minting_display_start
        try:
            dev = get_dev_wallet()
            user = get_user_wallet()
            mp = get_marketplace()
            if dev is None or user is None or mp is None:
                raise RuntimeError("Marketplace or wallets unavailable")

            dev_seed = dev.seed
            user_seed = user.seed
            client = mp.client
            # perform the mint (existing helper from protocol)
            NFT_data = give_character_to_user(client, dev_seed, user_seed, amount_to_escrow="3000000")
            # decode the hex-encoded URI JSON
            message = json.loads(bytes.fromhex(NFT_data['URI']))
            print("Minting NFT with data:", message)
            minting_message = message
            minting_display_start = pygame.time.get_ticks()
        except Exception as e:
            minting_error = str(e)
            print("mint failed:", e)
        finally:
            minting_loading = False

    th = threading.Thread(target=_mint, daemon=True)
    th.start()
    # switch state so the main loop shows the loading screen
    global game_state
    game_state = "minting"
    return


def connect_button_handler():
    # Start a background connection task and show a loading screen while it runs.
    global game_state, connecting_loading, connecting_error, _user_wallet
    game_state = "connecting"
    connecting_loading = True
    connecting_error = None

    def _connect():
        global connecting_loading, connecting_error, _user_wallet, game_state
        try:
            mp = get_marketplace()
            if mp is None:
                raise RuntimeError("Marketplace unavailable")
            # create a testnet wallet for the user
            _user_wallet = create_testnet_wallet(mp.client)
            authenticate(_user_wallet, mp.client, "Dungeon Ledger")
            game_state = "menu_connected"
        except Exception as e:
            connecting_error = str(e)
            print("connect failed:", e)
            # keep game_state as 'connecting' so UI shows error; user can press a key to return
        finally:
            connecting_loading = False

    th = threading.Thread(target=_connect, daemon=True)
    th.start()
    return
    

def marketplace_button_handler():
    # Immediately switch to the marketplace state so the UI appears
    # even if the network/API call fails.
    global game_state
    game_state = "marketplace"
    # spawn a background thread to fetch NFTs so the UI doesn't freeze
    global marketplace_nfts, marketplace_loading, marketplace_error
    marketplace_nfts = None
    marketplace_error = None
    marketplace_loading = True

    def _fetch_nfts():
        global marketplace_nfts, marketplace_loading, marketplace_error
        try:
            mp = get_marketplace()
            user = get_user_wallet()
            if mp is None or user is None:
                raise RuntimeError("Marketplace or dev wallet unavailable")
            nfts = mp.get_account_nfts(user.classic_address)
            marketplace_nfts = nfts
            print(f"Marketplace: NFTs for {user.classic_address}: {nfts}")
        except Exception as e:
            marketplace_error = str(e)
            print("marketplace failed:", e)
        finally:
            marketplace_loading = False

    th = threading.Thread(target=_fetch_nfts, daemon=True)
    th.start()

# ------------------------------------------------
# MAIN LOOì
# ------------------------------------------------
while True:
    now = pygame.time.get_ticks()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        # MENU EVENTS
        if game_state == "menu":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if button_rect.collidepoint(event.pos):
                    # Start connecting flow (shows loading screen)
                    connect_button_handler()
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                connect_button_handler()
            continue  # skip the rest

        # EVENTS for connecting state
        if game_state == "connecting":
            # while connecting, allow user to cancel on error with any key/mouse
            if event.type == pygame.KEYDOWN or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
                if connecting_error is not None:
                    connecting_error = None
                    game_state = "menu"
            continue

        # EVENTS for minting state
        if game_state == "minting":
            # if mint completed, any key or left-click continues to connected menu
            if event.type == pygame.KEYDOWN or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
                if minting_message is not None:
                    minting_message = None
                    minting_error = None
                    game_state = "menu_connected"
                elif minting_error is not None:
                    # clear error and return to connected menu
                    minting_error = None
                    game_state = "menu_connected"
            continue

        # EVENTS for minting state
        if game_state == "minting":
            # while minting, allow user to cancel on error with any key/mouse
            if event.type == pygame.KEYDOWN or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
                if minting_error is not None:
                    minting_error = None
                    game_state = "menu_connected"
            continue

        # EVENTS for connected menu (after clicking CONNECT)
        if game_state == "menu_connected":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if PLAY_BUTTON_RECT.collidepoint(event.pos):
                    game_state = "game"
                elif MINT_BUTTON_RECT.collidepoint(event.pos):
                    # call the mint_nft handler
                    mint_nft_button_handler()
                    # could set game_state = 'mint' to expand later
                elif MARKET_BUTTON_RECT.collidepoint(event.pos):
                    # call the marketplace handler
                    marketplace_button_handler()
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                # Enter from connected menu starts the game
                game_state = "game"
            continue

        # EVENTS for marketplace gamestate
        if game_state == "marketplace":
            # handle scroll, clicks (clicking outside panel returns to menu)
            # mouse wheel: MOUSEWHEEL or buttons 4/5
            if event.type == pygame.MOUSEWHEEL:
                marketplace_scroll = max(0, marketplace_scroll - event.y)
            if event.type == pygame.MOUSEBUTTONDOWN:
                # mouse wheel legacy
                if event.button == 4:
                    marketplace_scroll = max(0, marketplace_scroll - 1)
                elif event.button == 5:
                    marketplace_scroll += 1
                elif event.button == 1:
                    pos = event.pos
                    # if there are item rects, check clicks on them
                    clicked_item = None
                    for rect, idx in list(marketplace_item_rects):
                        if rect.collidepoint(pos):
                            clicked_item = idx
                            break
                    if clicked_item is not None and marketplace_nfts:
                        # open detail for this nft
                        marketplace_selected = marketplace_nfts[clicked_item]
                    else:
                        # click outside items -> return to connected menu
                        game_state = "menu_connected"
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if marketplace_selected is not None:
                        marketplace_selected = None
                    else:
                        game_state = "menu_connected"
                elif event.key == pygame.K_UP:
                    marketplace_scroll = max(0, marketplace_scroll - 1)
                elif event.key == pygame.K_DOWN:
                    marketplace_scroll += 1
                else:
                    # if connecting had an error and user presses any key, return
                    if game_state == "connecting" and connecting_error is not None:
                        game_state = "menu"
            continue

        # GAME EVENTS
        if game_state == "game":
            # ATTACK (SPACE)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                if player_has_sword and len(sword_attack_frames) > 0:
                    sword_attacking = True
                    sword_attack_index = 0
                    sword_attack_timer = 0
                    sword_attack_has_hit = False
                else:
                    punching = True
                    punch_start_time = now
                    punch_rect = punch_frame.get_rect(center=player_rect.center)
                    if enemy_alive and punch_rect.colliderect(enemy_hitbox):
                        enemy_hp -= 1
                        if enemy_hp <= 0:
                            enemy_alive = False
                            enemy_death_time = now

            # PICK UP SWORD (C)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_c:
                if dropped_sword_visible and dropped_sword_rect is not None and player_rect.colliderect(dropped_sword_rect):
                    player_has_sword = True
                    player_equipping = True
                    player_equip_start = now
                    dropped_sword_visible = False
                    dropped_sword_rect = None
                    dropped_sword_img = None

                # Toggle music mute with 'M'
            if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                try:
                    if pygame.mixer.get_init() is not None:
                        music_muted = not music_muted
                        if music_muted:
                            pygame.mixer.music.set_volume(0.0)
                        else:
                            pygame.mixer.music.set_volume(0.35)
                except Exception:
                    pass

    # ------------------------------------------------
    # UPDATE / DRAW PER STATE
    # ------------------------------------------------
    if game_state == "menu":
        draw_menu()
        pygame.display.flip()
        clock.tick(60)
        continue
    if game_state == "connecting":
        # show a simple loading screen while connecting
        WINDOW.blit(menu_background2, (0, 0))
        # center loading animation (fabbro frames) or fallback text
        if connecting_frames:
            # pick frame based on time
            idx = 0
            try:
                idx = (now // connecting_anim_speed) % len(connecting_frames)
            except Exception:
                idx = 0
            frm = connecting_frames[int(idx)]
            fr_rect = frm.get_rect(center=(WIDTH // 2, HEIGHT // 2))
            WINDOW.blit(frm, fr_rect.topleft)
        else:
            draw_text_with_outline(WINDOW, "Connecting...", title_font, (WIDTH // 2, HEIGHT // 2), (255, 215, 0), outline_color=(8,8,8), outline_width=2)
        if connecting_error:
            draw_text_with_outline(WINDOW, f"Error: {connecting_error}", overlay_font, (WIDTH // 2, HEIGHT // 2 + 80), (255, 100, 100), outline_color=(0,0,0), outline_width=1)
            draw_text_with_outline(WINDOW, "Press any key to return", overlay_font, (WIDTH // 2, HEIGHT // 2 + 120), (200,200,200), outline_color=(0,0,0), outline_width=1)
        pygame.display.flip()
        clock.tick(60)
        continue
    if game_state == "minting":
        # show loading animation while minting and then show minted NFT details
        WINDOW.blit(menu_background2, (0, 0))

        # if we haven't received the minted message yet, show loading animation/text
        if minting_message is None:
            # center loading animation (fabbro frames) or fallback text
            if connecting_frames:
                idx = 0
                try:
                    idx = (now // connecting_anim_speed) % len(connecting_frames)
                except Exception:
                    idx = 0
                frm = connecting_frames[int(idx)]
                fr_rect = frm.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 60))
                WINDOW.blit(frm, fr_rect.topleft)
            else:
                draw_text_with_outline(WINDOW, "Minting...", title_font, (WIDTH // 2, HEIGHT // 2), (255, 215, 0), outline_color=(8,8,8), outline_width=2)

            # if still minting, show a small status
            if minting_loading:
                draw_text_with_outline(WINDOW, "Minting in progress...", overlay_font, (WIDTH // 2, HEIGHT // 2 + 120), (200,200,200), outline_color=(0,0,0), outline_width=1)
            elif minting_error:
                draw_text_with_outline(WINDOW, f"Error: {minting_error}", overlay_font, (WIDTH // 2, HEIGHT // 2 + 120), (255, 100, 100), outline_color=(0,0,0), outline_width=1)
                draw_text_with_outline(WINDOW, "Press any key to return", overlay_font, (WIDTH // 2, HEIGHT // 2 + 160), (200,200,200), outline_color=(0,0,0), outline_width=1)
        else:
            # mint finished: stop animation and show the minted character and stats
            try:
                hero_img = pygame.image.load(minting_message["image"]).convert_alpha()
                hero_img = pygame.transform.scale(hero_img, (200, 200))
            except Exception:
                hero_img = pygame.Surface((200, 200), pygame.SRCALPHA)
                pygame.draw.rect(hero_img, (255, 0, 0), hero_img.get_rect(), 2)

            hero_rect = hero_img.get_rect(center=(WIDTH // 2, HEIGHT // 3))
            WINDOW.blit(hero_img, hero_rect.topleft)

            # Draw NFT information below the image
            y_offset = HEIGHT // 2  # Start below the image
            title_color = (255, 215, 0)  # Gold color for titles
            info_color = (255, 255, 255)  # White for values

            # Draw name and type (guard for missing keys)
            name = minting_message.get('name') if isinstance(minting_message, dict) else str(minting_message)
            mtype = minting_message.get('type') if isinstance(minting_message, dict) else ''
            draw_text_with_outline(WINDOW, f"Name: {name}", overlay_font, (WIDTH // 2, y_offset), info_color)
            draw_text_with_outline(WINDOW, f"Type: {mtype}", overlay_font, (WIDTH // 2, y_offset + 30), info_color)

            # Draw stats if present
            stat_y = y_offset + 90
            if isinstance(minting_message, dict) and 'stats' in minting_message and isinstance(minting_message['stats'], dict):
                draw_text_with_outline(WINDOW, "Stats:", overlay_font, (WIDTH // 2, y_offset + 60), title_color)
                for stat, value in minting_message['stats'].items():
                    draw_text_with_outline(WINDOW, f"{stat}: {value}", overlay_font, (WIDTH // 2, stat_y), info_color)
                    stat_y += 25

            # prompt user to continue
            draw_text_with_outline(WINDOW, "Press any key or click to continue", overlay_font, (WIDTH // 2, HEIGHT - 50), (200, 200, 200))

        pygame.display.flip()
        clock.tick(60)
        continue
    if game_state == "menu_connected":
        draw_connected_menu()

        pygame.display.flip()
        clock.tick(60)
        continue

    if game_state == "marketplace":
        # show marketplace background and a bottom panel with fetched NFTs
        WINDOW.blit(marketplace_background, (0, 0))

        # bottom panel
        panel_h = 220
        panel_y = HEIGHT - panel_h
        panel = pygame.Surface((WIDTH, panel_h), pygame.SRCALPHA)
        panel.fill((10, 10, 10, 180))  # translucent dark panel

        # content inside panel
        padding = 18
        x = padding
        y = padding
        line_h = overlay_font.get_linesize() + 6

        # Title for panel
        title_surf = overlay_font.render("NFTs (bottom):", True, (255, 215, 0))
        panel.blit(title_surf, (x, y))
        y += line_h

        # prepare item rects for click handling
        marketplace_item_rects.clear()

        # Show loading / error / list
        if marketplace_loading:
            load_surf = overlay_font.render("Loading NFTs…", True, (200,200,200))
            panel.blit(load_surf, (x, y))
        elif marketplace_error:
            err_surf = overlay_font.render(f"Error: {marketplace_error}", True, (255, 100, 100))
            panel.blit(err_surf, (x, y))
        elif marketplace_nfts:
            # determine how many items fit
            max_visible = max(1, (panel_h - 2 * padding - line_h) // line_h)
            start = marketplace_scroll
            start = max(0, min(start, max(0, len(marketplace_nfts) - 1)))
            end = min(len(marketplace_nfts), start + max_visible)

            for idx in range(start, end):
                itm = marketplace_nfts[idx]
                # try to parse nice display name and possible image
                text = None
                img_surf = None
                try:
                    if isinstance(itm, dict):
                        # if URI looks like hex-encoded JSON, decode
                        uri = itm.get('URI') if 'URI' in itm else itm.get('uri') if 'uri' in itm else None
                        if uri and isinstance(uri, str) and all(c in '0123456789abcdefABCDEF' for c in uri):
                            dec = bytes.fromhex(uri).decode('utf-8', errors='ignore')
                            try:
                                jd = json.loads(dec)
                                # prefer name field
                                if isinstance(jd, dict):
                                    text = jd.get('name') or jd.get('title') or str(jd)[:64]
                                    # try image field if it's a local path
                                    img = jd.get('image') or jd.get('img') if isinstance(jd, dict) else None
                                    if img and isinstance(img, str) and os.path.exists(img):
                                        try:
                                            img_surf = pygame.image.load(img).convert_alpha()
                                            img_surf = pygame.transform.scale(img_surf, (48, 48))
                                        except Exception:
                                            img_surf = None
                                else:
                                    text = dec[:64]
                            except Exception:
                                text = dec[:64]
                        elif 'NFTokenID' in itm:
                            text = itm.get('NFTokenID')
                        else:
                            text = json.dumps(itm)[:64]
                    else:
                        text = str(itm)[:64]
                except Exception:
                    text = str(itm)[:64]

                display_text = f"{text}" if text else "(unknown)"

                # draw optional thumbnail if available
                if img_surf:
                    panel.blit(img_surf, (x, y))
                    tx = x + 56
                else:
                    tx = x

                txt_surf = overlay_font.render(display_text, True, (230,230,230))
                panel.blit(txt_surf, (tx, y))

                # register hit rect (global coordinates)
                rect = pygame.Rect(tx, panel_y + y, WIDTH - tx - padding, line_h)
                marketplace_item_rects.append((rect, idx))

                y += line_h

            if len(marketplace_nfts) > end:
                more = overlay_font.render(f"... and {len(marketplace_nfts)-end} more", True, (180,180,180))
                panel.blit(more, (x, y))
        else:
            none_surf = overlay_font.render("No NFTs found.", True, (200,200,200))
            panel.blit(none_surf, (x, y))

        # blit the panel onto the window
        WINDOW.blit(panel, (0, panel_y))

        # if an item is selected, show a centered detail overlay
        if marketplace_selected is not None:
            sel = marketplace_selected
            overlay_w, overlay_h = 680, 420
            ox = (WIDTH - overlay_w)//2
            oy = (HEIGHT - overlay_h)//2
            overlay = pygame.Surface((overlay_w, overlay_h), pygame.SRCALPHA)
            overlay.fill((18,18,20,230))
            # title
            title = overlay_font.render("NFT Details", True, (255,215,0))
            overlay.blit(title, (18, 12))
            # body: try to show nice fields
            body_y = 48
            try:
                if isinstance(sel, dict):
                    # show name, NFTokenID and raw decoded URI JSON if possible
                    name = sel.get('NFTokenID') or sel.get('name') or ''
                    nf = overlay_font.render(f"ID: {sel.get('NFTokenID','')}", True, (220,220,220))
                    overlay.blit(nf, (18, body_y)); body_y += line_h
                    # try decode URI
                    uri = sel.get('URI') if 'URI' in sel else sel.get('uri') if 'uri' in sel else None
                    if uri and isinstance(uri, str) and all(c in '0123456789abcdefABCDEF' for c in uri):
                        try:
                            dec = bytes.fromhex(uri).decode('utf-8', errors='ignore')
                            jd = json.loads(dec)
                            jtxt = json.dumps(jd, indent=2)
                            # render first several lines
                            for line in jtxt.splitlines()[:12]:
                                s = overlay_font.render(line[:80], True, (200,200,200))
                                overlay.blit(s, (18, body_y)); body_y += overlay_font.get_linesize()
                        except Exception:
                            s = overlay_font.render(str(dec)[:240], True, (200,200,200))
                            overlay.blit(s, (18, body_y)); body_y += line_h
                    else:
                        s = overlay_font.render(json.dumps(sel)[:240], True, (200,200,200))
                        overlay.blit(s, (18, body_y)); body_y += line_h
                else:
                    s = overlay_font.render(str(sel)[:240], True, (200,200,200))
                    overlay.blit(s, (18, body_y)); body_y += line_h
            except Exception as e:
                err = overlay_font.render(f"Error showing details: {e}", True, (255,100,100))
                overlay.blit(err, (18, body_y))

            WINDOW.blit(overlay, (ox, oy))

        pygame.display.flip()
        clock.tick(60)
        continue

    # ========== GAME STATE ==========
    # MOVEMENT
    keys = pygame.key.get_pressed()
    dx = dy = 0
    if keys[pygame.K_LEFT] or keys[pygame.K_a]:
        dx = -PLAYER_SPEED
    if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
        dx = PLAYER_SPEED
    if keys[pygame.K_UP] or keys[pygame.K_w]:
        dy = -PLAYER_SPEED
    if keys[pygame.K_DOWN] or keys[pygame.K_s]:
        dy = PLAYER_SPEED

    is_moving = (dx != 0 or dy != 0)

    if not player_equipping and not sword_attacking and not punching:
        if dx != 0:
            player_rect.x += dx
            player_rect.clamp_ip(pygame.Rect(0, 0, WIDTH, HEIGHT))
            if collides_with_walls(player_rect):
                player_rect.x -= dx
        if dy != 0:
            player_rect.y += dy
            player_rect.clamp_ip(pygame.Rect(0, 0, WIDTH, HEIGHT))
            if collides_with_walls(player_rect):
                player_rect.y -= dy

    # END PUNCH
    if punching and now - punch_start_time > PUNCH_DURATION:
        punching = False

    # SWORD ATTACK
    if sword_attacking:
        if sword_attack_index == 0:
            sword_attack_timer += 0.25
            if sword_attack_timer >= 1:
                sword_attack_timer = 0
                sword_attack_index = 1
                sword_attack_hold_start = now

                if not sword_attack_has_hit and len(sword_attack_frames) > 1:
                    hit_rect = sword_attack_frames[1].get_rect(center=player_rect.center)

                    if enemy_alive and hit_rect.colliderect(enemy_hitbox):
                        enemy_hp -= 1
                        if enemy_hp <= 0:
                            enemy_alive = False
                            enemy_death_time = now

                    if dragon_alive and hit_rect.colliderect(dragon_hitbox):
                        dragon_hp -= 1
                        if dragon_hp <= 0:
                            dragon_alive = False

                    sword_attack_has_hit = True

        elif sword_attack_index == 1:
            if now - sword_attack_hold_start >= SWORD_ATTACK_HOLD:
                sword_attacking = False
                sword_attack_index = 0
                sword_attack_has_hit = False

    # PLAYER ANIM
    if is_moving and not punching and not player_equipping and not sword_attacking:
        player_frame_timer += player_frame_speed
        if player_frame_timer >= 1:
            player_frame_timer = 0
            player_frame_index = (player_frame_index + 1) % 6
    elif not punching and not player_equipping and not sword_attacking:
        player_frame_index = 0

    # DRAGON ANIM
    if dragon_alive:
        dragon_frame_timer += dragon_frame_speed
        if dragon_frame_timer >= 1:
            dragon_frame_timer = 0
            dragon_frame_index = (dragon_frame_index + 1) % len(dragon_frames)

    # SWORD DROP
    if enemy_death_time is not None and not dropped_sword_visible and dropped_sword_img is not None:
        if now - enemy_death_time >= SWORD_DROP_DELAY:
            dropped_sword_rect = dropped_sword_img.get_rect(
                midbottom=(enemy_draw_rect.centerx, enemy_draw_rect.top - 5)
            )
            dropped_sword_visible = True

    # END EQUIP
    if player_equipping and now - player_equip_start > EQUIP_DURATION:
        player_equipping = False

    # ------------------------------------------------
    # DRAW GAME
    # ------------------------------------------------
    WINDOW.blit(background, (0, 0))

    # dragon
    if dragon_alive:
        WINDOW.blit(dragon_frames[dragon_frame_index], DRAGON_POS)
    else:
        dead_rect = dragon_dead_img.get_rect(topleft=DRAGON_POS)
        WINDOW.blit(dragon_dead_img, dead_rect.topleft)

    # enemy
    if enemy_alive:
        WINDOW.blit(enemy_img, enemy_draw_rect.topleft)
    else:
        if enemy_dead_img:
            dead_rect = enemy_dead_img.get_rect(center=enemy_draw_rect.center)
            WINDOW.blit(enemy_dead_img, dead_rect.topleft)

    # sword on the ground
    if dropped_sword_visible and dropped_sword_img is not None and dropped_sword_rect is not None:
        WINDOW.blit(dropped_sword_img, dropped_sword_rect.topleft)

    # player
    if sword_attacking and len(sword_attack_frames) > 0:
        atk_surf = sword_attack_frames[min(sword_attack_index, len(sword_attack_frames) - 1)]
        atk_rect = atk_surf.get_rect(center=player_rect.center)
        WINDOW.blit(atk_surf, atk_rect.topleft)
    elif punching:
        pr = punch_frame.get_rect(center=player_rect.center)
        WINDOW.blit(punch_frame, pr.topleft)
    else:
        if player_has_sword:
            current_frames = player_frames_sword
        else:
            current_frames = player_frames_no_sword

        if player_equipping:
            equip_frame = player_frames_sword[4] if len(player_frames_sword) > 4 else player_frames_sword[0]
            fr_rect = equip_frame.get_rect(center=player_rect.center)
            WINDOW.blit(equip_frame, fr_rect.topleft)
        else:
            if player_has_sword and not is_moving:
                idle_idx = 4 if len(player_frames_sword) > 4 else 0
                frame_surf = player_frames_sword[idle_idx]
            else:
                frame_surf = current_frames[player_frame_index % len(current_frames)]
            fr_rect = frame_surf.get_rect(center=player_rect.center)
            WINDOW.blit(frame_surf, fr_rect.topleft)

    pygame.display.flip()
    clock.tick(60)
