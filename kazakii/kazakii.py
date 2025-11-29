# =======================================================
# КАЗАКИ 2025 — Версия 7 (V7)
# - Добавлены ресурсы: Food, Iron (коричневый), Stone
# - Spawn: вариант A (как Gold/Wood) — кучами по карте
# - Количество: Food 10, Iron 10, Stone 10
# - Скорости добычи: gold 16, wood 16, food 10, iron 8, stone 8
# - UI: Zолото, Дерево, Еда, Железо, Камень
# - Логика добычи и возврата обновлена
# - Смерть проверяется до morale
# =======================================================

import pygame
import random
import math
import sys
import time
from collections import deque, defaultdict

pygame.init()
pygame.font.init()
try:
    pygame.mixer.init()
except Exception:
    pass

# --- Конфигурация окна и мира ---
W, H = 1400, 900
FPS = 60
WORLD_W, WORLD_H = 3000, 2000
screen = pygame.display.set_mode((W, H))
clock = pygame.time.Clock()
pygame.display.set_caption("Казаки 2025 — V7")

# --- Цвета ---
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (34, 139, 34)
YELLOW = (255, 220, 0)
RED = (220, 20, 20)
BLUE = (20, 100, 220)
BROWN = (139, 90, 43)
IRON_BROWN = (120, 70, 30)  # коричневый для железа
STONE_GRAY = (190, 190, 190)
WOOD_BROWN = (100, 60, 20)
GRAY = (120, 120, 120)
DARK_GRAY = (40, 40, 40)
HP_GREEN = (80, 200, 50)
HP_RED = (220, 50, 50)
HP_BG = (40, 40, 40)
UI_BG = (30, 30, 70)

# --- Шрифты ---
font_small = pygame.font.SysFont("arial", 15)
font_med = pygame.font.SysFont("arial", 20, bold=True)
font_big = pygame.font.SysFont("arial", 30, bold=True)

# --- Простейшие спрайты ---
def create_cossack(team=1, archer=False, flipped=False):
    s = pygame.Surface((50, 74), pygame.SRCALPHA)
    col = BLUE if team == 1 else RED
    pygame.draw.rect(s, col, (15, 25, 20, 38))
    pygame.draw.rect(s, (100, 50, 0), (13, 60, 24, 12))
    pygame.draw.circle(s, (255, 200, 150), (25, 19), 10)
    pygame.draw.line(s, BLACK, (18, 24), (32, 24), 3)
    pygame.draw.circle(s, BLACK, (22, 17), 2)
    pygame.draw.circle(s, BLACK, (28, 17), 2)
    pygame.draw.polygon(s, (180, 0, 0), [(16, 8), (34, 8), (25, 17)])
    if archer:
        pygame.draw.arc(s, (139, 69, 19), (35, 25, 25, 40), 0, math.pi, 5)
        pygame.draw.line(s, (200, 200, 200), (43, 33), (49, 53), 3)
    else:
        pygame.draw.line(s, (200, 200, 200), (37, 33), (45, 57), 5)
    if flipped:
        s = pygame.transform.flip(s, True, False)
    return s

cossack_img = create_cossack(1, False)
archer_img = create_cossack(1, True)
enemy_img = create_cossack(2, False, flipped=True)

# --- Частицы ---
class Particle(pygame.sprite.Sprite):
    def __init__(self, x, y, color=RED, size=6):
        super().__init__()
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self.image, color, (size//2, size//2), size//2)
        self.rect = self.image.get_rect(center=(x, y))
        self.vx = random.randint(-6, 6)
        self.vy = random.randint(-10, -2)
        self.life = random.randint(20, 40)
    def update(self):
        self.rect.x += self.vx
        self.rect.y += self.vy
        self.vy += 0.5
        self.life -= 1
        if self.life <= 0:
            self.kill()

# --- Ресурсы ---
class ResourceNode(pygame.sprite.Sprite):
    def __init__(self, x, y, typ):
        super().__init__()
        self.type = typ  # 'gold','wood','food','iron','stone'
        self.amount = random.randint(700, 1700)
        self.image = pygame.Surface((56, 56), pygame.SRCALPHA)
        # draw according to type
        if typ == "gold":
            for _ in range(7):
                pygame.draw.circle(self.image, YELLOW, (random.randint(14, 42), random.randint(24, 52)), random.randint(6, 12))
        elif typ == "wood":
            pygame.draw.rect(self.image, WOOD_BROWN, (20, 12, 12, 40))
            for _ in range(5):
                pygame.draw.polygon(self.image, (0, 120, 0), [(random.randint(6, 50), random.randint(2, 24)), (random.randint(10, 46), random.randint(0, 10)), (random.randint(20, 40), random.randint(10, 30))])
        elif typ == "food":
            # draw sacks / grain
            pygame.draw.rect(self.image, (220, 200, 100), (8, 28, 40, 18))
            pygame.draw.circle(self.image, (240, 180, 80), (18, 20), 8)
            pygame.draw.circle(self.image, (240, 180, 80), (38, 22), 7)
        elif typ == "iron":
            # iron as brownish ore (by request)
            for _ in range(6):
                pygame.draw.circle(self.image, IRON_BROWN, (random.randint(12, 44), random.randint(18, 46)), random.randint(6, 10))
        elif typ == "stone":
            # stone piles
            for _ in range(5):
                pygame.draw.circle(self.image, STONE_GRAY, (random.randint(12, 44), random.randint(18, 44)), random.randint(8, 14))
        else:
            pygame.draw.rect(self.image, GRAY, (12, 12, 32, 32))
        self.rect = self.image.get_rect(center=(x, y))
        self.x, self.y = x, y
    def harvest(self, amt=16):
        take = min(amt, self.amount)
        self.amount -= take
        if self.amount <= 0:
            self.kill()
        return take

# --- Здания ---
class Building(pygame.sprite.Sprite):
    def __init__(self, x, y, team, main=False):
        super().__init__()
        self.team = team
        self.main = main
        self.max_hp = 3000 if main else 1800
        self.hp = self.max_hp
        self.image = pygame.Surface((94, 94), pygame.SRCALPHA)
        col = BLUE if team == 1 else RED
        pygame.draw.rect(self.image, col, (14, 34, 66, 56))
        pygame.draw.polygon(self.image, (80, 80, 80), [(14, 34), (47, 0), (80, 34)])
        self.rect = self.image.get_rect(center=(x, y))
        self.x, self.y = x, y
    def take_damage(self, dmg, particles, attacker=None):
        self.hp -= dmg
        for _ in range(10):
            particles.add(Particle(self.x, self.y))
        if self.hp <= 0:
            for _ in range(40):
                particles.add(Particle(self.x, self.y, RED))
            self.kill()
    def draw_hp_bar(self, surf, camx, camy):
        bar_w = 70
        bar_h = 8
        x = self.x - camx - bar_w//2
        y = self.y - camy + 50
        pygame.draw.rect(surf, HP_BG, (x, y, bar_w, bar_h))
        ratio = max(0, min(1, self.hp / self.max_hp))
        inner_w = int(bar_w * ratio)
        col = HP_GREEN if ratio > 0.5 else (200, 150, 0) if ratio > 0.25 else HP_RED
        pygame.draw.rect(surf, col, (x + 1, y + 1, max(0, inner_w - 2), bar_h - 2))
        pygame.draw.rect(surf, BLACK, (x, y, bar_w, bar_h), 1)
        if self.main:
            tag = font_small.render("Главное здание", True, WHITE)
            surf.blit(tag, (x + bar_w//2 - tag.get_width()//2, y + 12))

# --- Юниты ---
class Unit(pygame.sprite.Sprite):
    def __init__(self, x, y, team, utype="cossack"):
        super().__init__()
        self.team = team
        self.is_archer = utype == "archer"
        self.base_img = archer_img if self.is_archer and team == 1 else cossack_img if team == 1 else enemy_img
        self.image = self.base_img.copy()
        self.x, self.y = float(x), float(y)
        self.rect = self.image.get_rect(center=(int(self.x), int(self.y)))
        # movement
        self.speed = 2.6
        self.path = []  # optional path nodes
        # combat
        self.damage = 14 if self.is_archer else 18
        self.range = 140 if self.is_archer else 45
        self.cooldown = 0
        self.armor = 2 if not self.is_archer else 1
        self.max_hp = 240 if self.is_archer else 320
        self.hp = self.max_hp
        self.hp_regen = 0.03 if not self.is_archer else 0.015
        # state
        self.state = "idle"      # idle, move, attack, gather, return, retreat, assist
        self.target_pos = None
        self.target_ent = None
        self.gather_type = None
        self.carry = 0
        self.last_task = None
        # morale & AoE
        self.morale_threshold = int(self.max_hp * 0.28)
        self.retreat_target = None
        self.aoe_radius = 36 if not self.is_archer else 0
        self.id = id(self)

    # Простая функция избегания препятствий — толкает в сторону
    def avoid_obstacles(self, game):
        # push slightly away from buildings and other units to reduce clumping
        for o in list(game.buildings) + list(game.units):
            if o is self: continue
            dx = self.x - getattr(o, 'x', getattr(o, 'rect').centerx)
            dy = self.y - getattr(o, 'y', getattr(o, 'rect').centery)
            d = math.hypot(dx, dy)
            if d < 48 and d > 1:
                push = (48 - d) * 0.06
                self.x += (dx / d) * push
                self.y += (dy / d) * push

    def start_retreat(self, attacker=None):
        # retreat away from attacker or random point; save last task
        if self.state not in ('retreat',):
            self.last_task = (self.state, self.target_ent, self.target_pos, self.gather_type)
        if attacker:
            ax = getattr(attacker, 'x', getattr(attacker, 'rect').centerx)
            ay = getattr(attacker, 'y', getattr(attacker, 'rect').centery)
            dx = self.x - ax; dy = self.y - ay
            d = max(1, math.hypot(dx, dy))
            nx = self.x + (dx / d) * random.randint(200, 320)
            ny = self.y + (dy / d) * random.randint(200, 320)
        else:
            nx = self.x + random.randint(-180, 180)
            ny = self.y + random.randint(-180, 180)
        nx = max(20, min(WORLD_W - 20, nx))
        ny = max(20, min(WORLD_H - 20, ny))
        self.retreat_target = (nx, ny)
        self.state = 'retreat'

    def resume_last_task(self):
        if self.last_task:
            st, ent, pos, gtype = self.last_task
            self.state = st
            self.target_ent = ent
            self.target_pos = pos
            self.gather_type = gtype
            self.last_task = None

    def take_damage(self, dmg, particles, attacker=None):
        # damage applied
        net = max(1, dmg - self.armor)
        self.hp -= net
        for _ in range(6):
            particles.add(Particle(self.x, self.y, RED))

        # --- СМЕРТЬ СРАЗУ ---
        if self.hp <= 0:
            for _ in range(8):
                particles.add(Particle(self.x, self.y, RED))
            self.kill()
            return

        # morale: run away if low HP (после проверки смерти)
        if self.hp <= self.morale_threshold:
            self.start_retreat(attacker)
            return

        # AoE counterattack for melee units
        if attacker and not self.is_archer and self.aoe_radius > 0:
            # deal half damage in AoE to nearby enemies
            for e in list(self.groups()[0]):  # assumes units grouped together
                if isinstance(e, Unit) and e.team != self.team:
                    if math.hypot(e.x - self.x, e.y - self.y) <= self.aoe_radius:
                        e.hp -= max(1, self.damage // 2)

        # set aggro
        if attacker:
            self.target_ent = attacker
            self.state = 'attack'

    def update(self, game):
        # timers
        if self.cooldown > 0:
            self.cooldown -= 1
        # regen
        if self.hp < self.max_hp:
            self.hp = min(self.max_hp, self.hp + self.hp_regen)
        # simple avoidance
        self.avoid_obstacles(game)

        bob = math.sin(pygame.time.get_ticks() * 0.008 + (self.id % 10)) * 4

        # RETREAT behavior
        if self.state == 'retreat':
            if self.retreat_target:
                tx, ty = self.retreat_target
                dx = tx - self.x; dy = ty - self.y
                dist = math.hypot(dx, dy)
                if dist > 6:
                    self.x += dx / dist * self.speed * 1.08
                    self.y += dy / dist * self.speed * 1.08
                else:
                    # recovered enough?
                    if self.hp >= min(self.max_hp * 0.6, self.morale_threshold + 10):
                        self.resume_last_task()
            self.rect.center = (int(self.x), int(self.y + bob))
            return

        # ASSIST behavior (simplified)
        if self.state == 'assist':
            if not self.target_ent or getattr(self.target_ent, 'hp', 0) <= 0:
                self.resume_last_task()
            else:
                tx = getattr(self.target_ent, 'x', getattr(self.target_ent, 'rect').centerx)
                ty = getattr(self.target_ent, 'y', getattr(self.target_ent, 'rect').centery)
                dx = tx - self.x; dy = ty - self.y
                d = math.hypot(dx, dy)
                if d > 18:
                    self.x += dx / d * self.speed
                    self.y += dy / d * self.speed
                else:
                    if d < self.range and self.cooldown == 0 and hasattr(self.target_ent, 'take_damage'):
                        self.target_ent.take_damage(self.damage, game.particles, attacker=self)
                        self.cooldown = 70 if self.is_archer else 45
            self.rect.center = (int(self.x), int(self.y + bob))
            return

        # ATTACK behavior
        if self.state == 'attack':
            enemies = [e for e in list(game.units) + list(game.buildings) if getattr(e, 'team', 0) != self.team and getattr(e, 'hp', 1) > 0]
            if not enemies:
                self.state = 'idle'
                self.target_ent = None
            else:
                if not self.target_ent or getattr(self.target_ent, 'hp', 0) <= 0:
                    self.target_ent = min(enemies, key=lambda e: math.hypot(self.x - getattr(e, 'x', getattr(e, 'rect').centerx), self.y - getattr(e, 'y', getattr(e, 'rect').centery)))
                tx = getattr(self.target_ent, 'x', getattr(self.target_ent, 'rect').centerx)
                ty = getattr(self.target_ent, 'y', getattr(self.target_ent, 'rect').centery)
                dist = math.hypot(self.x - tx, self.y - ty)
                # if target dangerous -> retreat possibility
                if self.target_ent and hasattr(self.target_ent, 'damage'):
                    incoming = max(1, getattr(self.target_ent, 'damage') - self.armor)
                    if self.hp <= incoming + 2:
                        self.start_retreat(self.target_ent)
                        self.rect.center = (int(self.x), int(self.y + bob))
                        return
                # move/attack
                if dist > max(12, self.range * 0.6):
                    self.x += (tx - self.x) / dist * self.speed
                    self.y += (ty - self.y) / dist * self.speed
                else:
                    if dist < self.range and self.cooldown == 0 and hasattr(self.target_ent, 'take_damage'):
                        # attack and apply AoE if melee
                        self.target_ent.take_damage(self.damage, game.particles, attacker=self)
                        if not self.is_archer and self.aoe_radius > 0:
                            for e in list(game.units):
                                if e.team != self.team and math.hypot(e.x - self.target_ent.x, e.y - self.target_ent.y) <= self.aoe_radius:
                                    e.hp -= max(1, self.damage // 3)
                        self.cooldown = 70 if self.is_archer else 45
            self.rect.center = (int(self.x), int(self.y + bob))
            return

        # GATHER / RETURN / MOVE / IDLE
        if self.state == 'gather' and self.gather_type:
            # Amount per type
            harvest_amounts = {
                'gold': 16,
                'wood': 16,
                'food': 10,
                'iron': 8,
                'stone': 8
            }
            # find available resources of that type
            res = [r for r in game.resources if r.type == self.gather_type and r.amount > 0]
            if res:
                # if target_ent invalid — pick nearest
                if not self.target_ent or not isinstance(self.target_ent, ResourceNode) or self.target_ent.amount <= 0:
                    self.target_ent = min(res, key=lambda r: math.hypot(self.x - r.x, self.y - r.y))
                self.target_pos = (self.target_ent.x, self.target_ent.y)
                # approach and harvest (tighter distance)
                if math.hypot(self.x - self.target_ent.x, self.y - self.target_ent.y) < 30:
                    amt = harvest_amounts.get(self.target_ent.type, 10)
                    got = self.target_ent.harvest(amt)
                    if got:
                        self.carry += got
                        if self.carry >= 100:
                            # go to nearest base
                            bases = [b for b in game.buildings if b.team == self.team]
                            if bases:
                                base = min(bases, key=lambda b: math.hypot(self.x - b.x, self.y - b.y))
                                self.target_ent = base
                                self.target_pos = (base.x, base.y)
                                self.state = 'return'
                else:
                    # move toward target
                    tx, ty = self.target_pos
                    dx = tx - self.x; dy = ty - self.y
                    d = math.hypot(dx, dy)
                    if d > 4:
                        self.x += dx / d * self.speed
                        self.y += dy / d * self.speed
            else:
                self.state = 'idle'
        elif self.state == 'return':
            bases = [b for b in game.buildings if b.team == self.team]
            if bases:
                base = min(bases, key=lambda b: math.hypot(self.x - b.x, self.y - b.y))
                if math.hypot(self.x - base.x, self.y - base.y) < 80:
                    # deposit resources appropriately
                    if self.gather_type == 'gold':
                        if self.team == 1:
                            game.gold += self.carry
                        else:
                            game.ai_gold += self.carry
                    elif self.gather_type == 'wood':
                        if self.team == 1:
                            game.wood += self.carry
                        else:
                            game.ai_wood += self.carry
                    elif self.gather_type == 'food':
                        if self.team == 1:
                            game.food += self.carry
                        else:
                            game.ai_food += self.carry
                    elif self.gather_type == 'iron':
                        if self.team == 1:
                            game.iron += self.carry
                        else:
                            game.ai_iron += self.carry
                    elif self.gather_type == 'stone':
                        if self.team == 1:
                            game.stone += self.carry
                        else:
                            game.ai_stone += self.carry

                    self.carry = 0
                    self.state = 'gather' if self.gather_type else 'idle'
                else:
                    tx, ty = base.x, base.y
                    dx = tx - self.x; dy = ty - self.y
                    d = math.hypot(dx, dy)
                    if d > 4:
                        self.x += dx / d * self.speed
                        self.y += dy / d * self.speed
            else:
                self.state = 'idle'
        elif self.state == 'move' and self.target_pos:
            tx, ty = self.target_pos
            dx = tx - self.x; dy = ty - self.y
            d = math.hypot(dx, dy)
            if d > 6:
                self.x += dx / d * self.speed
                self.y += dy / d * self.speed
            else:
                self.state = 'idle'
                self.target_pos = None

        # IDLE reactive aggro
        if self.state == 'idle':
            nearby = [e for e in list(game.units) + list(game.buildings) if getattr(e,'team',0) != self.team and math.hypot(self.x - getattr(e,'x', getattr(e,'rect').centerx), self.y - getattr(e,'y', getattr(e,'rect').centery)) < 160 and getattr(e,'hp',1) > 0]
            if nearby:
                self.last_task = ('idle', None, None, None)
                self.target_ent = min(nearby, key=lambda e: math.hypot(self.x - getattr(e,'x', getattr(e,'rect').centerx), self.y - getattr(e,'y', getattr(e,'rect').centery)))
                self.state = 'attack'

        self.rect.center = (int(self.x), int(self.y + bob))

    def draw_hp_bar(self, surf, camx, camy):
        bar_w = 46
        bar_h = 6
        x = self.x - camx - bar_w // 2
        y = self.y - camy - 36
        pygame.draw.rect(surf, HP_BG, (x, y, bar_w, bar_h))
        ratio = max(0, min(1, self.hp / self.max_hp))
        inner_w = int(bar_w * ratio)
        col = HP_GREEN if ratio > 0.5 else (200,150,0) if ratio > 0.25 else HP_RED
        pygame.draw.rect(surf, col, (x + 1, y + 1, max(0, inner_w - 2), bar_h - 2))
        pygame.draw.rect(surf, BLACK, (x, y, bar_w, bar_h), 1)

# --- Формирования ---
def line_formation(i):
    return (i % 14) * 48 - 300, (i // 14) * 65

# --- Game ---
class Game:
    def __init__(self):
        self.units = pygame.sprite.Group()
        self.buildings = pygame.sprite.Group()
        self.resources = pygame.sprite.Group()
        self.particles = pygame.sprite.Group()
        # player resources
        self.gold, self.wood = 1200, 1000
        self.food, self.iron, self.stone = 0, 0, 0
        # ai resources
        self.ai_gold, self.ai_wood = 900, 700
        self.ai_food, self.ai_iron, self.ai_stone = 0, 0, 0
        self.selected = []
        self.drag_start = None
        self.formation = line_formation
        self.message_queue = deque(maxlen=6)
        self.state = 'MENU'
        self.game_over_reason = ''
        self.buttons = []
        self.create_menu_buttons()
        self.camx, self.camy = 0, 0
        self.cam_speed = 12
        self.edge_scroll_margin = 40
        self.edge_scroll_speed = 10
        self.minimap_w, self.minimap_h = 300, 160
        self.minimap_rect = pygame.Rect(W - self.minimap_w - 12, 12, self.minimap_w, self.minimap_h)
        self.minimap_pulse = 0.0
        self.ai_build_timer = 0
        self.ai_produce_timer = 0
        # groups hotkeys: dict index->list
        self.hotgroups = defaultdict(list)
        # resource spawn counts (from user)
        self.spawn_food = 10
        self.spawn_iron = 10
        self.spawn_stone = 10

    def create_menu_buttons(self):
        self.buttons = []
        w = 300; h = 72
        cx = W // 2; cy = H // 2; spacing = 24
        rect_start = pygame.Rect(cx - w//2, cy - h - spacing, w, h)
        rect_quit = pygame.Rect(cx - w//2, cy + spacing, w, h)
        self.buttons.append(('start', rect_start, 'Начать игру'))
        self.buttons.append(('quit', rect_quit, 'Выход'))

    def team_has_main(self, team):
        return any(b for b in self.buildings if b.team == team and getattr(b, 'main', False))

    def new_game(self):
        self.units.empty(); self.buildings.empty(); self.resources.empty(); self.particles.empty()
        self.buildings.add(Building(400, 400, 1, main=True))
        self.buildings.add(Building(WORLD_W - 400, WORLD_H - 400, 2, main=True))
        # initial units
        for i in range(14):
            self.units.add(Unit(450 + i * 42, 440, 1, "cossack"))
            self.units.add(Unit(WORLD_W - 450 - i * 42, WORLD_H - 440, 2, "cossack"))
        for i in range(8):
            self.units.add(Unit(420 + i * 60, 510, 1, "archer"))

        # spawn resources similar to previous behavior (mix gold/wood clusters)
        for _ in range(36):
            cx = random.randint(200, WORLD_W - 200)
            cy = random.randint(200, WORLD_H - 200)
            typ = random.choice(["gold","wood"])
            for _ in range(random.randint(4,8)):
                a = random.random() * math.tau
                d = random.randint(40, 120)
                self.resources.add(ResourceNode(cx + math.cos(a)*d, cy + math.sin(a)*d, typ))

        # spawn new resource types (Food, Iron, Stone) according to user counts
        for _ in range(self.spawn_food):
            cx = random.randint(200, WORLD_W - 200)
            cy = random.randint(200, WORLD_H - 200)
            for _ in range(random.randint(3,6)):
                a = random.random() * math.tau
                d = random.randint(20, 90)
                self.resources.add(ResourceNode(int(cx + math.cos(a)*d), int(cy + math.sin(a)*d), "food"))
        for _ in range(self.spawn_iron):
            cx = random.randint(200, WORLD_W - 200)
            cy = random.randint(200, WORLD_H - 200)
            for _ in range(random.randint(3,6)):
                a = random.random() * math.tau
                d = random.randint(20, 90)
                self.resources.add(ResourceNode(int(cx + math.cos(a)*d), int(cy + math.sin(a)*d), "iron"))
        for _ in range(self.spawn_stone):
            cx = random.randint(200, WORLD_W - 200)
            cy = random.randint(200, WORLD_H - 200)
            for _ in range(random.randint(3,6)):
                a = random.random() * math.tau
                d = random.randint(20, 90)
                self.resources.add(ResourceNode(int(cx + math.cos(a)*d), int(cy + math.sin(a)*d), "stone"))

        # starting resources
        self.gold, self.wood = 1400, 1200
        self.food, self.iron, self.stone = 120, 80, 80
        self.ai_gold, self.ai_wood = 900, 700
        self.ai_food, self.ai_iron, self.ai_stone = 40, 30, 30

        self.selected = []
        self.state = 'PLAY'
        self.game_over_reason = ''
        # center camera around player's main if exists
        main = next((b for b in self.buildings if b.team == 1 and b.main), None)
        if main:
            self.camx = max(0, min(WORLD_W - W, main.x - W // 2))
            self.camy = max(0, min(WORLD_H - (H - 140), main.y - (H - 140)//2))

    def add_message(self, txt, ttl=3.0):
        self.message_queue.appendleft((txt, time.time()+ttl))

    def world_to_screen(self, wx, wy):
        return int(wx - self.camx), int(wy - self.camy)

    def screen_to_world(self, sx, sy):
        return sx + self.camx, sy + self.camy

    def draw_fog(self, surf):
        fog = pygame.Surface((W, H), pygame.SRCALPHA)
        fog.fill((0,0,0,220))
        for u in self.units:
            if u.team == 1:
                sx, sy = self.world_to_screen(u.x, u.y)
                pygame.draw.circle(fog, (0,0,0,0), (int(sx), int(sy)), 240)
        for b in self.buildings:
            if b.team == 1:
                sx, sy = self.world_to_screen(b.x, b.y)
                pygame.draw.circle(fog, (0,0,0,0), (int(sx), int(sy)), 320)
        surf.blit(fog, (0,0))

    def draw_ui(self, surf):
        panel = pygame.Surface((W, 140))
        panel.fill(UI_BG)
        pygame.draw.rect(panel, (20,20,60), (0,0,W,140), 6)
        buttons = [
            ("U","Казак (80з)", self.gold >= 80 and self.team_has_main(1)),
            ("Y","Стрелец (60з)", self.gold >= 60 and self.team_has_main(1)),
            ("H","Дом (120д)", self.wood >= 120 and self.team_has_main(1)),
        ]
        n = len(buttons); margin = 28; total_w = W - margin*2; slot = total_w // n
        for i, (k, txt, ok) in enumerate(buttons):
            x = margin + i*slot + (slot - 220)//2
            col = (100,230,100) if ok else (70,70,70)
            pygame.draw.rect(panel, col, (x, 20, 220, 100), border_radius=6)
            panel.blit(font_big.render(k, True, BLACK), (x + 98, 26))
            panel.blit(font_small.render(txt, True, BLACK if ok else GRAY), (x + 18, 100 - 28))
        surf.blit(panel, (0, H - 140))
        # top information: show all resources (Russian long names)
        info = f"Золото: {int(self.gold)}   Дерево: {int(self.wood)}   Еда: {int(self.food)}   Железо: {int(self.iron)}   Камень: {int(self.stone)}   Население: {len([u for u in self.units if u.team==1])}"
        pygame.draw.rect(surf, (0,0,0,180), (0,0,W,60))
        surf.blit(font_big.render(info, True, YELLOW), (20, 12))
        # minimap
        self.minimap_pulse += 0.06
        mm = pygame.Surface((self.minimap_w, self.minimap_h))
        mm.fill((18,80,30))
        pygame.draw.rect(mm, (10,40,10), (0,0,self.minimap_w, self.minimap_h), 4)
        for b in self.buildings:
            mx = int((b.x / WORLD_W) * self.minimap_w)
            my = int((b.y / WORLD_H) * self.minimap_h)
            col = (0,200,200) if b.team == 1 else (200,60,60)
            pygame.draw.circle(mm, col, (mx, my), 4)
        for u in self.units:
            mx = int((u.x / WORLD_W) * self.minimap_w)
            my = int((u.y / WORLD_H) * self.minimap_h)
            pulse = 1 + 0.6 * math.sin(self.minimap_pulse + (u.id % 5))
            r = max(1, int(2 * pulse))
            col = (0,200,200) if u.team == 1 else (200,50,50)
            pygame.draw.circle(mm, col, (mx, my), r)
        view_x = int(self.camx / WORLD_W * self.minimap_w)
        view_y = int(self.camy / WORLD_H * self.minimap_h)
        view_w = max(6, int(W / WORLD_W * self.minimap_w))
        view_h = max(6, int((H-140) / WORLD_H * self.minimap_h))
        pygame.draw.rect(mm, (255,255,255), (view_x, view_y, view_w, view_h), 1)
        surf.blit(mm, (self.minimap_rect.x, self.minimap_rect.y))

    def draw(self):
        screen.fill((18,120,18))
        for gx in range(0, WORLD_W, 300):
            sx1, sy1 = self.world_to_screen(gx, 0)
            sx2, sy2 = self.world_to_screen(gx, WORLD_H)
            pygame.draw.line(screen, (20,90,20), (sx1, sy1), (sx2, sy2), 1)
        for gy in range(0, WORLD_H, 300):
            sx1, sy1 = self.world_to_screen(0, gy)
            sx2, sy2 = self.world_to_screen(WORLD_W, gy)
            pygame.draw.line(screen, (20,90,20), (sx1, sy1), (sx2, sy2), 1)
        # resources
        for r in self.resources:
            sx, sy = self.world_to_screen(r.x, r.y)
            screen.blit(r.image, (sx - r.image.get_width()//2, sy - r.image.get_height()//2))
        # buildings
        for b in list(self.buildings):
            sx, sy = self.world_to_screen(b.x, b.y)
            screen.blit(b.image, (sx - b.image.get_width()//2, sy - b.image.get_height()//2))
            b.draw_hp_bar(screen, self.camx, self.camy)
        # units
        for u in sorted(self.units, key=lambda u: u.y):
            sx, sy = self.world_to_screen(u.x, u.y)
            screen.blit(u.image, (sx - u.image.get_width()//2, sy - u.image.get_height()//2))
            # highlight selected
            if u in self.selected:
                pygame.draw.rect(screen, (255,255,255), (sx - u.image.get_width()//2 - 2, sy - u.image.get_height()//2 - 2, u.image.get_width()+4, u.image.get_height()+4), 2)
            u.draw_hp_bar(screen, self.camx, self.camy)
        for p in list(self.particles):
            screen.blit(p.image, (p.rect.x - self.camx, p.rect.y - self.camy))
        self.draw_fog(screen)
        self.draw_ui(screen)
        if self.drag_start:
            x, y = pygame.mouse.get_pos()
            r = pygame.Rect(self.drag_start, (x - self.drag_start[0], y - self.drag_start[1]))
            r.normalize()
            pygame.draw.rect(screen, WHITE, r, 2)
        pygame.display.flip()

    # central near_entity function
    def near_entity(self, wx, wy, ent):
        ex = getattr(ent, 'x', None)
        ey = getattr(ent, 'y', None)
        if ex is None or ey is None:
            try:
                ex = ent.rect.centerx
                ey = ent.rect.centery
            except Exception:
                return False
        dist = math.hypot(ex - wx, ey - wy)
        if isinstance(ent, ResourceNode):
            sprite_rad = max(ent.rect.width, ent.rect.height)//2
            return dist < (sprite_rad + 18)
        if isinstance(ent, Building):
            sprite_rad = max(ent.rect.width, ent.rect.height)//2
            return dist < max(120, sprite_rad + 30)
        if isinstance(ent, Unit):
            return dist < 56
        return dist < 60

    def handle_menu_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            for key, rect, label in self.buttons:
                if rect.collidepoint(pos):
                    if key == 'start':
                        self.new_game()
                    elif key == 'quit':
                        pygame.quit(); sys.exit()

    def handle_game_over_event(self, event, back_rect):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if back_rect.collidepoint(event.pos):
                self.state = 'MENU'

    def handle_events(self):
        for e in pygame.event.get():
            if self.state == 'MENU':
                if e.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                self.handle_menu_event(e)
                continue
            if self.state == 'GAME_OVER':
                if e.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                    self.state = 'MENU'
                continue
            # global quit
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            # minimap click
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.minimap_rect.collidepoint(e.pos):
                mx, my = e.pos
                relx = (mx - self.minimap_rect.x) / self.minimap_w
                rely = (my - self.minimap_rect.y) / self.minimap_h
                self.camx = int(relx * WORLD_W - W//2)
                self.camy = int(rely * WORLD_H - H//2)
                self.camx = max(0, min(max(0, WORLD_W - W), self.camx))
                self.camy = max(0, min(max(0, WORLD_H - (H - 140)), self.camy))
            # left click start drag/select (ignore UI & minimap)
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and e.pos[1] < H - 140 and not self.minimap_rect.collidepoint(e.pos):
                self.drag_start = e.pos
            # mouse up -> click or selection rectangle
            if e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag_start:
                x1, y1 = self.drag_start
                x2, y2 = pygame.mouse.get_pos()
                dx = x2 - x1; dy = y2 - y1
                # single click
                if abs(dx) < 6 and abs(dy) < 6:
                    wx, wy = self.screen_to_world(x2, y2)
                    clicked = None
                    for u in self.units:
                        if u.team != 1: continue
                        sx, sy = self.world_to_screen(u.x, u.y)
                        rect = pygame.Rect(sx - u.image.get_width() // 2, sy - u.image.get_height() // 2, u.image.get_width(), u.image.get_height())
                        if rect.collidepoint((x2, y2)):
                            clicked = u
                            break
                    mods = pygame.key.get_mods()
                    shift = mods & pygame.KMOD_SHIFT
                    if clicked:
                        if shift:
                            # add/remove to selection
                            if clicked in self.selected:
                                self.selected.remove(clicked)
                            else:
                                self.selected.append(clicked)
                        else:
                            self.selected = [clicked]
                    else:
                        if not shift:
                            self.selected = []
                else:
                    rect_screen = pygame.Rect(min(x1,x2), min(y1,y2), abs(dx), abs(dy))
                    selected_world = []
                    for u in self.units:
                        sx, sy = self.world_to_screen(u.x, u.y)
                        if rect_screen.collidepoint((sx, sy)) and u.team == 1:
                            selected_world.append(u)
                    mods = pygame.key.get_mods()
                    if mods & pygame.KMOD_SHIFT:
                        # add to selection
                        for u in selected_world:
                            if u not in self.selected:
                                self.selected.append(u)
                    else:
                        self.selected = selected_world
                self.drag_start = None

            # RIGHT CLICK: commands
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 3 and self.selected:
                wx, wy = self.screen_to_world(*e.pos)

                # find target with priority resources -> buildings -> units
                target = None
                for r in self.resources:
                    if self.near_entity(wx, wy, r):
                        target = r
                        break
                if target is None:
                    for b in self.buildings:
                        if self.near_entity(wx, wy, b):
                            target = b
                            break
                if target is None:
                    for u2 in self.units:
                        if self.near_entity(wx, wy, u2):
                            target = u2
                            break

                # If target is resource, distribute selected units across nearest resource nodes of that type
                if isinstance(target, ResourceNode):
                    same_type = [r for r in self.resources if r.type == target.type and r.amount > 0]
                    # sort resources by distance to clicked point
                    same_type_sorted = sorted(same_type, key=lambda r: math.hypot(r.x - wx, r.y - wy))
                    # assign each selected unit to a resource in round-robin nearest-first manner
                    for i, u in enumerate(self.selected):
                        assigned = None
                        if same_type_sorted:
                            assigned = same_type_sorted[i % len(same_type_sorted)]
                        else:
                            assigned = target
                        u.target_ent = assigned
                        u.target_pos = (assigned.x, assigned.y)
                        u.state = 'gather'
                        u.gather_type = assigned.type
                else:
                    # for attack or move commands use formation offsets
                    for i, u in enumerate(self.selected):
                        off = self.formation(i) if len(self.selected) > 1 else (0,0)
                        tx = wx + off[0]; ty = wy + off[1]
                        if target and getattr(target, 'team', 0) != 1 and getattr(target, 'hp', None) is not None:
                            u.state = 'attack'
                            u.target_ent = target
                            u.target_pos = (getattr(target,'x', getattr(target,'rect').centerx), getattr(target,'y', getattr(target,'rect').centery))
                        else:
                            u.state = 'move'
                            u.target_ent = None
                            u.target_pos = (tx, ty)

            # KEY EVENTS: camera, production, hotgroups
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_w:
                    self.camy = max(0, self.camy - self.cam_speed)
                if e.key == pygame.K_s:
                    self.camy = min(WORLD_H - (H-140), self.camy + self.cam_speed)
                if e.key == pygame.K_a:
                    self.camx = max(0, self.camx - self.cam_speed)
                if e.key == pygame.K_d:
                    self.camx = min(WORLD_W - W, self.camx + self.cam_speed)
                if e.key == pygame.K_u:
                    if not self.team_has_main(1):
                        self.add_message('Нельзя нанимать — главное здание уничтожено')
                    elif self.gold >= 80:
                        base = next((b for b in self.buildings if b.team == 1), None)
                        if base:
                            self.gold -= 80
                            self.units.add(Unit(base.x + 60, base.y, 1, 'cossack'))
                if e.key == pygame.K_y:
                    if not self.team_has_main(1):
                        self.add_message('Нельзя нанимать — главное здание уничтожено')
                    elif self.gold >= 60:
                        base = next((b for b in self.buildings if b.team == 1), None)
                        if base:
                            self.gold -= 60
                            self.units.add(Unit(base.x + 60, base.y, 1, 'archer'))
                if e.key == pygame.K_h:
                    if not self.team_has_main(1):
                        self.add_message('Нельзя строить — главное здание уничтожено')
                    elif self.wood >= 120:
                        mx, my = self.screen_to_world(*pygame.mouse.get_pos())
                        self.wood -= 120
                        self.buildings.add(Building(mx, my, 1))
                if e.key == pygame.K_ESCAPE:
                    self.selected = []
                if e.key == pygame.K_f:
                    self.selected = [u for u in self.units if u.team == 1]
                # hotkeys groups: Ctrl + 1..9 set, 1..9 recall
                if e.key >= pygame.K_1 and e.key <= pygame.K_9:
                    idx = e.key - pygame.K_1 + 1
                    mods = pygame.key.get_mods()
                    if mods & pygame.KMOD_CTRL:
                        # set group
                        self.hotgroups[idx] = list(self.selected)
                        self.add_message(f"Группа {idx} сохранена")
                    else:
                        # recall group
                        group = self.hotgroups.get(idx, [])
                        if group:
                            self.selected = [u for u in group if u in self.units and u.team == 1]

    def update(self):
        if self.state != 'PLAY': return
        mx, my = pygame.mouse.get_pos()
        if not self.minimap_rect.collidepoint((mx,my)) and my < H - 140:
            if mx < self.edge_scroll_margin:
                self.camx = max(0, self.camx - self.edge_scroll_speed)
            elif mx > W - self.edge_scroll_margin:
                self.camx = min(WORLD_W - W, self.camx + self.edge_scroll_speed)
            if my < self.edge_scroll_margin:
                self.camy = max(0, self.camy - self.edge_scroll_speed)
            elif my > (H - 140) - self.edge_scroll_margin:
                self.camy = min(WORLD_H - (H-140), self.camy + self.edge_scroll_speed)

        for u in list(self.units):
            u.update(self)
        self.particles.update()
        self.ai_behavior()

        # fallback AI behavior for idle enemy units (simple)
        for u in [x for x in self.units if x.team == 2 and x.state == 'idle']:
            targets = list(self.resources) + [x for x in self.units if x.team == 1] + [b for b in self.buildings if b.team == 1]
            if targets:
                t = min(targets, key=lambda x: math.hypot(u.x - getattr(x,'x', x.rect.centerx), u.y - getattr(x,'y', x.rect.centery)))
                u.target_ent = t
                u.target_pos = (getattr(t,'x', getattr(t,'rect').centerx), getattr(t,'y', getattr(t,'rect').centery))
                u.state = 'gather' if isinstance(t, ResourceNode) else 'attack'
                if isinstance(t, ResourceNode): u.gather_type = t.type

        # victory conditions
        enemy_units = any(u for u in self.units if u.team == 2)
        enemy_buildings = any(b for b in self.buildings if b.team == 2)
        player_units = any(u for u in self.units if u.team == 1)
        player_buildings = any(b for b in self.buildings if b.team == 1)
        if not player_units and not player_buildings:
            for u in [x for x in list(self.units) if x.team == 1]:
                for _ in range(8): self.particles.add(Particle(u.x, u.y, RED))
                u.kill()
            self.game_over_reason = 'LOSE'
            self.state = 'GAME_OVER'
        if not enemy_units and not enemy_buildings:
            for u in [x for x in list(self.units) if x.team == 2]:
                for _ in range(8): self.particles.add(Particle(u.x, u.y, RED))
                u.kill()
            for b in [bb for bb in list(self.buildings) if bb.team == 2]:
                for _ in range(6): self.particles.add(Particle(b.x, b.y, RED))
                b.kill()
            self.game_over_reason = 'WIN'
            self.state = 'GAME_OVER'

        # clamp camera
        visible_h = H - 140
        self.camx = max(0, min(WORLD_W - W, self.camx))
        self.camy = max(0, min(WORLD_H - visible_h, self.camy))

    def ai_behavior(self):
        self.ai_build_timer = max(0, self.ai_build_timer - 1)
        self.ai_produce_timer = max(0, self.ai_produce_timer - 1)
        # improved AI: gather, build, produce, attack decisions
        for u in [x for x in self.units if x.team == 2 and x.state == 'idle']:
            res = [r for r in self.resources if r.amount > 0]
            if res and (self.ai_gold < 200 or self.ai_wood < 150 or random.random() < 0.7):
                t = min(res, key=lambda r: math.hypot(u.x - r.x, u.y - r.y))
                u.target_ent = t
                u.target_pos = (t.x, t.y)
                u.state = 'gather'
                u.gather_type = t.type
            else:
                targets = [b for b in self.buildings if b.team == 1] + [x for x in self.units if x.team == 1]
                if targets:
                    t = min(targets, key=lambda e: math.hypot(u.x - getattr(e,'x', e.rect.centerx), u.y - getattr(e,'y', e.rect.centery)))
                    u.target_ent = t
                    u.target_pos = (getattr(t,'x', getattr(t,'rect').centerx), getattr(t,'y', getattr(t,'rect').centery))
                    u.state = 'attack'
        ai_main = next((b for b in self.buildings if b.team == 2 and b.main), None)
        if ai_main and self.ai_produce_timer == 0:
            if self.ai_gold >= 120 and random.random() < 0.75:
                self.ai_gold -= 80
                self.units.add(Unit(ai_main.x - 80 + random.randint(-20,20), ai_main.y + random.randint(-20,20), 2, 'cossack'))
                self.ai_produce_timer = 80
            elif self.ai_gold >= 60:
                self.ai_gold -= 60
                self.units.add(Unit(ai_main.x - 80 + random.randint(-20,20), ai_main.y + random.randint(-20,20), 2, 'archer'))
                self.ai_produce_timer = 80
        if self.ai_build_timer == 0 and self.ai_wood >= 120 and random.random() < 0.35:
            if ai_main:
                bx = ai_main.x - random.randint(120,220)
                by = ai_main.y + random.randint(-40, 120)
                self.ai_wood -= 120
                self.buildings.add(Building(bx, by, 2))
                self.ai_build_timer = 500
        if random.random() < 0.01:
            self.ai_gold += 6
            self.ai_wood += 3
        # group attack occasionally
        if ai_main and self.ai_gold > 300 and len([u for u in self.units if u.team == 2]) > 10 and random.random() < 0.02:
            target = next((b for b in self.buildings if b.team == 1 and b.main), None)
            if not target:
                targets = [b for b in self.buildings if b.team == 1]
                if targets: target = random.choice(targets)
            if target:
                attackers = [u for u in self.units if u.team == 2][:max(6, int(len(self.units)*0.2))]
                for a in attackers:
                    a.last_task = (a.state, a.target_ent, a.target_pos, a.gather_type)
                    a.target_ent = target
                    a.state = 'attack'
                    a.cooldown = 0

    def run(self):
        back_rect = None
        while True:
            self.handle_events()
            self.update()
            if self.state == 'MENU':
                self.draw_menu()
            elif self.state == 'PLAY':
                self.draw()
            elif self.state == 'GAME_OVER':
                self.draw()
                back_rect = self.draw_game_over()
                for e in pygame.event.get():
                    if e.type == pygame.QUIT: pygame.quit(); sys.exit()
                    self.handle_game_over_event(e, back_rect)
            clock.tick(FPS)

    def draw_menu(self):
        screen.fill(DARK_GRAY)
        title = font_big.render("КАЗАКИ 2025 - V7", True, YELLOW)
        screen.blit(title, (W//2 - title.get_width()//2, H//4 - 40))
        for key, rect, label in self.buttons:
            pygame.draw.rect(screen, (220,220,220), rect)
            pygame.draw.rect(screen, BLACK, rect, 3)
            txt = font_med.render(label, True, BLACK)
            screen.blit(txt, (rect.centerx - txt.get_width()//2, rect.centery - txt.get_height()//2))
        hint = font_small.render("Нажмите 'Начать игру' или 'Выход'", True, WHITE)
        screen.blit(hint, (W//2 - hint.get_width()//2, H//4 + 40))
        pygame.display.flip()

# --- Запуск ---
if __name__ == '__main__':
    Game().run()
