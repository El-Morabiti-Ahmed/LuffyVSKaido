"""SNAKEMAN: a small, complete arcade brawler built with Pygame.

Run with: python main.py
Controls: WASD / arrows to move, J to punch, K to launch a Python Gun,
          Space to flashstep, Enter to start, Esc to pause or return to menu.

Everything in assets/ is replaceable. Keep the filenames (or edit ASSETS below)
when dropping in your own artwork and sounds. The game has vector fallbacks.
"""
from __future__ import annotations

import math
import os
import random
import sys
from pathlib import Path

import pygame

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
WIDTH, HEIGHT = 1000, 640
FPS = 60
WHITE = (248, 245, 232)
INK = (25, 25, 37)
GOLD = (255, 190, 61)
RED = (229, 75, 69)
BLUE = (62, 116, 202)
CYAN = (92, 224, 233)
ORANGE = (244, 150, 55)
BLACK = (22, 18, 29)


def load_image(name: str) -> pygame.Surface | None:
    path = ASSETS / "sprites" / name
    try:
        image = pygame.image.load(str(path)).convert_alpha()
        # Normalize once at startup. High-resolution replacement sprites can be
        # several thousand pixels wide; scaling them inside every draw is costly.
        if image.get_size() != (112, 112):
            image = pygame.transform.smoothscale(image, (112, 112))
        return image
    except (pygame.error, FileNotFoundError):
        return None


class SoundBank:
    def __init__(self) -> None:
        self.sounds: dict[str, pygame.mixer.Sound | None] = {}
        if not pygame.mixer.get_init():
            try:
                pygame.mixer.init()
            except pygame.error:
                return
        for name in ("punch", "hit", "burst", "win", "lose"):
            try:
                self.sounds[name] = pygame.mixer.Sound(str(ASSETS / "sounds" / f"{name}.wav"))
            except (pygame.error, FileNotFoundError):
                self.sounds[name] = None

    def play(self, name: str) -> None:
        sound = self.sounds.get(name)
        if sound:
            sound.play()


class Fighter:
    def __init__(self, x: float, y: float, player: bool = False) -> None:
        self.x, self.y = x, y
        self.player = player
        self.hp = 100
        self.max_hp = 100
        self.facing = 1 if player else -1
        self.attack_cd = 0.0
        self.attack_windup = 0.0
        self.stun = 0.0
        self.hit_streak = 0
        self.streak_timer = 0.0
        self.invuln = 0.0
        self.dodge = 0.0
        self.flash = 0.0
        self.anim = 0.0
        self.special = 0.0
        self.snake_mode = False
        self.gear5_mode = False
        self.gear5_used = False
        self.gear5_time = 0.0
        self.haki = 100.0
        self.haki_locked = False
        self.haki_regen_delay = 0.0
        self.stamina = 100.0
        self.max_stamina = 100.0
        self.landed_hits = 0
        self.thunder_ready = False
        self.thunder_windup = False
        self.dead = False

    def rect(self) -> pygame.Rect:
        return pygame.Rect(round(self.x - 25), round(self.y - 47), 50, 88)


class Game:
    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("SNAKEMAN | Gear Fourth Showdown")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 20, bold=True)
        self.small = pygame.font.SysFont("arial", 15, bold=True)
        self.big = pygame.font.SysFont("arial", 52, bold=True)
        self.mid = pygame.font.SysFont("arial", 29, bold=True)
        self.sounds = SoundBank()
        self.images = {key: load_image(f"{key}.png") for key in
                       ("luffy", "kaido", "python_gun")}
        # Accept both common spellings; the supplied project asset is snakeman.png.
        self.images["snake_man"] = load_image("snakeman.png") or load_image("snake_man.png")
        self.images["gear5"] = load_image("gear5.png")
        self.state = "menu"
        self.reset()

    def reset(self) -> None:
        self.player = Fighter(250, 480, True)
        self.player.max_hp = 200
        self.player.hp = self.player.max_hp
        self.enemy = Fighter(750, 480)
        self.enemy.max_hp = 240
        self.enemy.hp = self.enemy.max_hp
        self.timer = 90.0
        self.combo = 0
        self.combo_time = 0.0
        self.score = 0
        self.shots: list[dict] = []
        self.particles: list[dict] = []
        self.flashsteps: list[dict] = []
        self.shake = 0.0
        self.gear_flash = 0.0
        self.haki_timer = 0.0
        self.haki_center = (WIDTH//2, HEIGHT//2)
        self.block_timer = 0.0
        self.block_text = ""
        self.message = ""

    def text(self, value: str, x: int, y: int, color=WHITE, font=None, center=False) -> None:
        surf = (font or self.font).render(value, True, color)
        rect = surf.get_rect(center=(x, y)) if center else surf.get_rect(topleft=(x, y))
        self.screen.blit(surf, rect)

    def bar(self, x: int, y: int, w: int, h: int, value: float, maximum: float,
            color: tuple[int, int, int], label: str) -> None:
        pygame.draw.rect(self.screen, (22, 25, 39), (x-3, y-3, w+6, h+6), border_radius=7)
        pygame.draw.rect(self.screen, (67, 69, 83), (x, y, w, h), border_radius=5)
        fill = max(0, min(w, round(w * value / maximum)))
        if fill:
            pygame.draw.rect(self.screen, color, (x, y, fill, h), border_radius=5)
        self.text(label, x, y-24, WHITE, self.small)

    def burst(self, x: float, y: float, color=GOLD, count=12) -> None:
        for _ in range(count):
            angle = random.random() * math.tau
            speed = random.uniform(70, 250)
            self.particles.append({"x": x, "y": y, "vx": math.cos(angle)*speed,
                                  "vy": math.sin(angle)*speed, "life": random.uniform(.2, .55),
                                  "max": .55, "color": color, "size": random.randint(2, 6)})

    def start_gear(self) -> None:
        if self.player.special >= 100 and not self.player.snake_mode:
            self.player.special = 0
            self.player.snake_mode = True
            self.player.snake_time = 12.0
            self.gear_flash = .7
            self.shake = .3
            self.sounds.play("burst")
            self.burst(self.player.x, self.player.y-25, CYAN, 35)

    def attack_mode(self) -> str:
        if self.player.gear5_mode:
            return "gear5"
        return "gear4" if self.player.snake_mode else "gear1"

    @staticmethod
    def attack_color(mode: str) -> tuple[int, int, int]:
        return {"gear1": ORANGE, "gear4": RED, "gear5": BLACK}[mode]

    def register_stun_hit(self, target: Fighter) -> None:
        if target.streak_timer <= 0:
            target.hit_streak = 0
        target.hit_streak += 1
        target.streak_timer = 3.2
        if target.hit_streak >= 3:
            # Kaido braces through hits while committing to Thunder Bagua.
            if target is self.enemy and target.thunder_windup:
                target.hit_streak = 0
                return
            target.stun = 1.0
            target.attack_windup = 0
            target.hit_streak = 0
            target.flash = max(target.flash, .28)
            self.burst(target.x, target.y-55, GOLD, 14)

    def trigger_haki_clash(self) -> None:
        p, e = self.player, self.enemy
        self.haki_center = ((p.x+e.x)/2, (p.y+e.y)/2-25)
        self.haki_timer = .42
        self.shake = .22
        self.burst(self.haki_center[0], self.haki_center[1], RED, 10)
        self.burst(self.haki_center[0], self.haki_center[1], WHITE, 8)
        if not e.thunder_windup:
            e.attack_windup = 0
            e.stun = max(e.stun, .35)

    def hit_enemy(self, ranged=False, mode: str | None = None) -> None:
        if self.enemy.dead or self.enemy.invuln > 0:
            return
        if random.random() < .20:
            self.enemy.flash = .12
            self.block_timer = .65
            self.block_text = "BLOCKED!"
            self.shake = .06
            self.burst(self.enemy.x, self.enemy.y-32, GOLD, 11)
            return
        mode = mode or self.attack_mode()
        damage_rate = {"gear1": .01, "gear4": .03, "gear5": .10}[mode]
        damage = self.enemy.max_hp * damage_rate
        self.enemy.hp = max(0, round(self.enemy.hp-damage, 6))
        self.enemy.flash = .17
        self.enemy.invuln = .16
        self.enemy.x += self.player.facing * (18 if not ranged else 12)
        self.enemy.x = max(80, min(WIDTH-80, self.enemy.x))
        self.register_stun_hit(self.enemy)
        self.combo += 1
        self.combo_time = 1.3
        self.score += round(damage * 10)
        if mode == "gear1":
            self.player.special = min(100, self.player.special + (9 if not ranged else 14))
        self.shake = .12
        self.sounds.play("hit")
        self.burst(self.enemy.x, self.enemy.y-25, self.attack_color(mode), 8)
        if self.enemy.hp == 0:
            self.enemy.dead = True
            self.state = "win"
            self.sounds.play("win")

    def awaken_gear5(self) -> None:
        """Give Luffy one Gear 5 awakening when his health first reaches zero."""
        p = self.player
        if p.gear5_used:
            self.state = "lose"
            self.sounds.play("lose")
            return
        p.gear5_used = True
        p.hp = p.max_hp
        p.special = 0
        p.snake_mode = False
        p.gear5_mode = True
        p.gear5_time = 4.0
        p.stun = 0
        p.invuln = 1.5
        self.gear_flash = .9
        self.shake = .35
        self.sounds.play("burst")
        self.burst(p.x, p.y-24, WHITE, 38)

    def update(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        p, e = self.player, self.enemy
        p.anim += dt * (8 if keys[pygame.K_a] or keys[pygame.K_d] or keys[pygame.K_LEFT] or keys[pygame.K_RIGHT] else 3)
        for f in (p, e):
            f.attack_cd = max(0, f.attack_cd-dt)
            f.invuln = max(0, f.invuln-dt)
            f.flash = max(0, f.flash-dt)
            f.dodge = max(0, f.dodge-dt)
            f.stun = max(0, f.stun-dt)
            f.streak_timer = max(0, f.streak_timer-dt)
        self.timer = max(0, self.timer-dt)
        self.combo_time = max(0, self.combo_time-dt)
        if self.combo_time == 0:
            self.combo = 0
        self.shake = max(0, self.shake-dt)
        self.gear_flash = max(0, self.gear_flash-dt)
        self.haki_timer = max(0, self.haki_timer-dt)
        self.block_timer = max(0, self.block_timer-dt)
        p.haki_regen_delay = max(0, p.haki_regen_delay-dt)
        if p.haki_regen_delay == 0 and p.haki < 100:
            p.haki = min(100, p.haki + (27 if p.haki_locked else 10)*dt)
            if p.haki_locked and p.haki >= 100:
                p.haki_locked = False
        p.stamina = min(p.max_stamina, p.stamina + 26*dt)
        if p.snake_mode:
            p.snake_time -= dt
            p.special = max(0, p.special - (100 / 12) * dt)
            if p.snake_time <= 0:
                p.snake_mode = False
        if p.gear5_mode:
            p.gear5_time -= dt
            if p.gear5_time <= 0:
                p.gear5_mode = False

        speed = 280 if p.gear5_mode else (250 if p.snake_mode else 215)
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        if p.stun > 0:
            dx = dy = 0
        length = math.hypot(dx, dy) or 1
        if dx:
            p.facing = 1 if dx > 0 else -1
        p.x += dx / length * speed * dt
        p.y += dy / length * speed * dt
        p.x = max(55, min(WIDTH-55, p.x))
        p.y = max(365, min(HEIGHT-55, p.y))

        # Kaido follows, but pauses after each telegraphed attack.
        e.facing = 1 if p.x > e.x else -1
        dist = math.hypot(p.x-e.x, p.y-e.y)
        if e.stun <= 0 and dist > 76:
            e.x += e.facing * 330 * dt
            e.y += max(-1, min(1, (p.y-e.y)/max(1, dist))) * 90 * dt
        if e.stun <= 0 and e.attack_windup > 0:
            e.attack_windup = max(0, e.attack_windup-dt)
            if e.attack_windup == 0 and dist < 125 and p.invuln <= 0 and p.dodge <= 0:
                thunder = e.thunder_windup
                basic_rate = .10 if not p.snake_mode and not p.gear5_mode else .05
                damage = p.max_hp * (.15 if thunder else basic_rate)
                p.hp = max(0, p.hp-damage)
                p.invuln = .55 if thunder else .48
                if thunder:
                    p.stun = max(p.stun, 1.0)
                    p.hit_streak = 0
                    p.streak_timer = 0
                    e.thunder_ready = False
                    e.thunder_windup = False
                    self.burst(p.x, p.y-25, RED, 24)
                    self.burst(e.x, e.y-35, GOLD, 14)
                    self.shake = .45
                else:
                    e.landed_hits += 1
                    if e.landed_hits >= 3:
                        e.landed_hits = 0
                        e.thunder_ready = True
                    self.register_stun_hit(p)
                    self.burst(p.x, p.y-25, RED, 7)
                    self.shake = .18
                self.sounds.play("burst" if thunder else "hit")
                if p.hp == 0:
                    self.awaken_gear5()
        elif e.stun <= 0 and e.attack_windup <= 0 and dist < 92 and e.attack_cd <= 0:
            e.thunder_windup = e.thunder_ready
            e.attack_cd = 1.45 if e.thunder_windup else .82
            e.attack_windup = .72 if e.thunder_windup else .16

        for shot in self.shots[:]:
            # Python Gun is a rubber arm: extend toward the target, then snap back.
            shot["reach"] += shot["speed"] * dt
            tip_x = shot["origin_x"] + shot["direction"] * shot["reach"]
            if not shot["hit"] and math.hypot(tip_x-e.x, shot["origin_y"]-(e.y-20)) < 62:
                self.hit_enemy(ranged=True, mode=shot["mode"])
                shot["hit"] = True
                shot["returning"] = True
            if shot["reach"] >= shot["max_reach"]:
                shot["returning"] = True
            if shot["returning"]:
                shot["reach"] -= shot["speed"] * 1.4 * dt
            if shot["reach"] <= 0:
                self.shots.remove(shot)
        for particle in self.particles[:]:
            particle["x"] += particle["vx"] * dt
            particle["y"] += particle["vy"] * dt
            particle["vy"] += 250 * dt
            particle["life"] -= dt
            if particle["life"] <= 0:
                self.particles.remove(particle)
        for effect in self.flashsteps[:]:
            effect["life"] -= dt
            if effect["life"] <= 0:
                self.flashsteps.remove(effect)
        if self.timer <= 0 and self.state == "playing":
            self.state = "win" if p.hp > e.hp else "lose"

    def draw_fighter(self, fighter: Fighter) -> None:
        x, y = int(fighter.x), int(fighter.y)
        is_p = fighter.player
        base = (244, 150, 55) if is_p else (115, 62, 61)
        if fighter.gear5_mode:
            base = (241, 238, 226)
        elif fighter.snake_mode:
            base = (65, 212, 221)
        if fighter.flash > 0:
            base = WHITE
        if fighter.invuln > 0 and int(fighter.invuln*22) % 2:
            return
        # Drop in a transparent PNG sprite named luffy.png / kaido.png to replace this figure.
        if is_p and fighter.gear5_mode and self.images["gear5"]:
            sprite_key = "gear5"
        elif is_p and fighter.snake_mode and self.images["snake_man"]:
            sprite_key = "snake_man"
        else:
            sprite_key = "luffy" if is_p else "kaido"
        img = self.images[sprite_key]
        if img:
            frame = img
            if fighter.facing < 0:
                frame = pygame.transform.flip(frame, True, False)
            self.screen.blit(frame, frame.get_rect(midbottom=(x, y+18)))
            if fighter.snake_mode and is_p:
                # Keep the transformation obvious even with a plain replacement sprite.
                pygame.draw.ellipse(self.screen, (115, 252, 250), (x-34, y-75, 68, 82), 3)
                pygame.draw.arc(self.screen, (255, 244, 198), (x-29, y-69, 58, 70),
                                pygame.time.get_ticks()/180, pygame.time.get_ticks()/180+4.2, 3)
            if fighter.gear5_mode and is_p:
                t = pygame.time.get_ticks()/170
                for i in range(3):
                    bob = math.sin(t+i*2.1)*5
                    pygame.draw.arc(self.screen, (250, 250, 242),
                                    (x-41-i*4, y-77+i*18+bob, 82+i*8, 40),
                                    t+i, t+i+4.6, 5)
            self.draw_stun_mark(fighter, x, y)
            return
        pygame.draw.ellipse(self.screen, (27, 28, 37), (x-35, y+32, 70, 16))
        # rubbery arms, torso and shorts
        pygame.draw.line(self.screen, base, (x-10, y-4), (x-27*fighter.facing, y+14), 13)
        pygame.draw.line(self.screen, base, (x+10, y-4), (x+29*fighter.facing, y+10), 13)
        pygame.draw.ellipse(self.screen, base, (x-18, y-31, 36, 48))
        pygame.draw.rect(self.screen, (70, 76, 145) if is_p else (84, 49, 50), (x-17, y+8, 34, 21), border_radius=5)
        pygame.draw.line(self.screen, (239, 201, 152), (x-9, y+23), (x-12, y+37), 8)
        pygame.draw.line(self.screen, (239, 201, 152), (x+9, y+23), (x+13, y+37), 8)
        pygame.draw.circle(self.screen, (238, 189, 145), (x, y-40), 16)
        if is_p:
            pygame.draw.arc(self.screen, (212, 45, 52), (x-13, y-59, 26, 23), math.pi, math.tau, 5)
            pygame.draw.arc(self.screen, (82, 46, 36), (x-13, y-57, 26, 23), math.pi, math.tau, 3)
            pygame.draw.line(self.screen, INK, (x+3*fighter.facing, y-42), (x+10*fighter.facing, y-41), 2)
        else:
            pygame.draw.line(self.screen, (46, 34, 32), (x-9, y-42), (x+9, y-42), 4)
            pygame.draw.circle(self.screen, RED, (x-18, y-17), 5)
            pygame.draw.circle(self.screen, RED, (x+18, y-17), 5)
        # Snakeman aura coils
        if fighter.gear5_mode:
            pygame.draw.arc(self.screen, WHITE, (x-22, y-62, 44, 32), math.pi, math.tau, 8)
            pygame.draw.circle(self.screen, WHITE, (x-17, y-43), 9)
            pygame.draw.circle(self.screen, WHITE, (x+17, y-43), 9)
            pygame.draw.rect(self.screen, (203, 57, 61), (x-17, y+12, 34, 6))
        if fighter.snake_mode:
            for i in range(3):
                wobble = math.sin(pygame.time.get_ticks()/100+i) * 5
                pygame.draw.arc(self.screen, (115, 252, 250), (x-31-i*3, y-51+i*17+wobble, 62+i*6, 35), 0, math.pi*1.7, 2)
        self.draw_stun_mark(fighter, x, y)

    def draw_stun_mark(self, fighter: Fighter, x: int, y: int) -> None:
        if fighter.stun <= 0:
            return
        t = pygame.time.get_ticks()/130
        for i in range(3):
            a = t+i*math.tau/3
            cx, cy = round(x+math.cos(a)*22), round(y-68+math.sin(a)*7)
            pygame.draw.circle(self.screen, GOLD, (cx, cy), 4)

    def draw(self) -> None:
        self.screen.fill((33, 48, 69))
        # arena, distant sea and warm sunset
        pygame.draw.rect(self.screen, (56, 103, 138), (0, 0, WIDTH, 355))
        pygame.draw.circle(self.screen, (255, 199, 118), (820, 115), 57)
        for i in range(5):
            pygame.draw.arc(self.screen, (87+i*7, 126+i*7, 151+i*7), (i*230-70, 205+i*14, 340, 100), 0, math.pi, 3)
        pygame.draw.rect(self.screen, (186, 137, 92), (0, 355, WIDTH, HEIGHT-355))
        pygame.draw.rect(self.screen, (215, 164, 111), (0, 355, WIDTH, 15))
        for i in range(16):
            x = (i*83+30) % WIDTH
            pygame.draw.line(self.screen, (169, 120, 83), (x, 390), (x-10, 630), 1)
        offset = (random.randint(-5, 5), random.randint(-4, 4)) if self.shake else (0, 0)
        arena = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        previous = self.screen
        self.screen = arena
        self.draw_flashsteps()
        self.draw_fighter(self.player)
        self.draw_fighter(self.enemy)
        self.draw_haki_clash()
        for shot in self.shots:
            self.draw_python_gun(shot)
        for part in self.particles:
            pygame.draw.circle(self.screen, part["color"], (int(part["x"]), int(part["y"])), part["size"])
        self.screen = previous
        self.screen.blit(arena, offset)
        self.bar(40, 43, 330, 22, self.player.hp, self.player.max_hp, (57, 196, 121), "LUFFY")
        self.bar(WIDTH-370, 43, 330, 22, self.enemy.hp, self.enemy.max_hp, RED, "KAIDO")
        self.bar(350, 97, 300, 15, self.player.special, 100, CYAN, "GEAR FOURTH")
        self.bar(350, 136, 300, 15, self.player.haki, 100, (238, 211, 117), "HAKI")
        self.bar(350, 175, 300, 15, self.player.stamina, self.player.max_stamina,
                 (116, 207, 139), "STAMINA")
        self.text(f"{int(self.timer):02d}", WIDTH//2, 48, WHITE, self.mid, True)
        self.text(f"SCORE  {self.score:06d}", 42, 119, WHITE, self.small)
        if self.combo > 1 and self.combo_time:
            self.text(f"{self.combo} HIT COMBO!", 500, 210, GOLD, self.mid, True)
        if self.player.snake_mode:
            self.text(f"SNAKEMAN  {self.player.snake_time:0.1f}s", 500, 243, CYAN, self.font, True)
        elif self.player.gear5_mode:
            self.text(f"GEAR 5  {self.player.gear5_time:0.1f}s", 500, 243, WHITE, self.font, True)
        if self.player.haki_locked:
            self.text("HAKI EMPTY — ATTACKS LOCKED", 500, 269, GOLD, self.small, True)
        if self.enemy.thunder_windup and self.enemy.attack_windup > 0:
            self.text("THUNDER BAGUA!", round(self.enemy.x), round(self.enemy.y-105), RED, self.font, True)
        if self.block_timer > 0:
            self.text(self.block_text, round(self.enemy.x), round(self.enemy.y-80), GOLD, self.font, True)
        if self.state == "menu":
            self.overlay("SNAKEMAN", "GEAR FOURTH: THE SNAKE-MAN", "Press ENTER to fight", "WASD move   J punch   K Python Gun   SPACE dodge   G transform")
        elif self.state == "paused":
            self.overlay("PAUSED", "Catch your breath.", "Press ESC to continue", "")
        elif self.state in ("win", "lose"):
            title = "KING OF THE PIRATES!" if self.state == "win" else "KNOCKED OUT"
            self.overlay(title, "You defeated Kaido!" if self.state == "win" else "Kaido wins this round.",
                         f"Final score: {self.score}", "Press ENTER to play again   |   ESC for menu")
        if self.gear_flash:
            glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            awakening = self.player.gear5_mode
            glow.fill((255, 255, 245, int(150*self.gear_flash/.9)) if awakening
                      else (74, 240, 245, int(120*self.gear_flash/.7)))
            self.screen.blit(glow, (0, 0))
            self.text("GEAR 5 AWAKENING!" if awakening else "SNAKEMAN!",
                      WIDTH//2, HEIGHT//2, WHITE, self.big, True)
        pygame.display.flip()

    def draw_flashsteps(self) -> None:
        for effect in self.flashsteps:
            x1, y1 = effect["start"]
            x2, y2 = effect["end"]
            dx, dy = x2-x1, y2-y1
            length = math.hypot(dx, dy) or 1
            px, py = -dy/length, dx/length
            width = max(1, round(5*effect["life"]/.22))
            for offset in (-8, 0, 8):
                start = (round(x1+px*offset), round(y1+py*offset-30))
                end = (round(x2+px*offset), round(y2+py*offset-30))
                pygame.draw.line(self.screen, (248, 250, 255) if offset == 0 else CYAN,
                                 start, end, width)
            pygame.draw.circle(self.screen, WHITE, (round(x1), round(y1-30)), 12)

    def draw_haki_clash(self) -> None:
        if self.haki_timer <= 0:
            return
        cx, cy = map(round, self.haki_center)
        phase = pygame.time.get_ticks()/35
        for idx, color in enumerate((BLACK, RED, WHITE)):
            points = []
            for i in range(9):
                x = cx-72+i*18
                y = cy + math.sin(i*2.1+phase+idx)*25 + (12 if i % 2 else -12)
                points.append((round(x), round(y)))
            pygame.draw.lines(self.screen, color, False, points, 5 if idx == 0 else 3)
        pygame.draw.circle(self.screen, WHITE, (cx, cy), 8)

    def draw_python_gun(self, shot: dict) -> None:
        """Draw a long, wavy arm from Luffy's shoulder to its traveling fist."""
        reach = max(0, shot["reach"])
        direction = shot["direction"]
        ox, oy = shot["origin_x"], shot["origin_y"]
        points = []
        steps = max(2, int(reach / 16))
        phase = pygame.time.get_ticks() / 65
        for i in range(steps + 1):
            t = i / steps
            wave = math.sin(t * math.pi * 3 + phase) * min(14, reach * .045) * t
            points.append((round(ox + direction * reach * t), round(oy + wave)))
        if len(points) >= 2:
            skin = self.attack_color(shot["mode"])
            pygame.draw.lines(self.screen, (91, 45, 43), False, points, 21)
            pygame.draw.lines(self.screen, skin, False, points, 15)
            # A few wrapped bands give the stretched arm a rubbery, coiling look.
            for t in (.25, .50, .75):
                bx = round(ox + direction * reach * t)
                by = round(oy + math.sin(t * math.pi * 3 + phase) * min(14, reach * .045) * t)
                band = WHITE if shot["mode"] == "gear5" else (255, 160, 160) if shot["mode"] == "gear4" else GOLD
                pygame.draw.circle(self.screen, band, (bx, by), 3)
        end = (round(ox + direction * reach), round(oy + math.sin(phase + math.pi*3) * min(14, reach*.045)))
        pygame.draw.circle(self.screen, skin, end, 12)
        highlight = WHITE if shot["mode"] == "gear5" else (255, 160, 160) if shot["mode"] == "gear4" else (255, 220, 179)
        pygame.draw.circle(self.screen, highlight, end, 6)

    def overlay(self, title: str, subtitle: str, action: str, controls: str) -> None:
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((13, 18, 31, 184))
        self.screen.blit(shade, (0, 0))
        self.text(title, WIDTH//2, 220, CYAN if title == "SNAKEMAN" else GOLD, self.big, True)
        self.text(subtitle, WIDTH//2, 285, WHITE, self.mid, True)
        self.text(action, WIDTH//2, 354, GOLD, self.font, True)
        if controls:
            self.text(controls, WIDTH//2, 407, WHITE, self.small, True)

    def run(self) -> None:
        running = True
        while running:
            dt = min(self.clock.tick(FPS)/1000, .04)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        if self.state == "playing":
                            self.state = "paused"
                        elif self.state == "paused":
                            self.state = "playing"
                        elif self.state in ("win", "lose"):
                            self.state = "menu"
                    elif event.key == pygame.K_RETURN and self.state in ("menu", "win", "lose"):
                        self.reset()
                        self.state = "playing"
                    elif self.state == "playing" and self.player.stun <= 0:
                        p = self.player
                        if event.key == pygame.K_SPACE and p.dodge <= 0 and p.stamina >= 35:
                            keys = pygame.key.get_pressed()
                            dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
                            dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
                            if dx == 0 and dy == 0:
                                dx = p.facing
                            distance = math.hypot(dx, dy) or 1
                            dx, dy = dx/distance, dy/distance
                            start = (p.x, p.y)
                            p.x = max(55, min(WIDTH-55, p.x+dx*190))
                            p.y = max(365, min(HEIGHT-55, p.y+dy*190))
                            self.flashsteps.append({"start":start, "end":(p.x,p.y), "life":.22})
                            p.dodge = .38
                            p.invuln = .30
                            p.stamina = max(0, p.stamina-35)
                            self.burst(start[0], start[1]-20, WHITE, 10)
                            self.burst(p.x, p.y-20, CYAN, 8)
                        elif event.key == pygame.K_g:
                            self.start_gear()
                        elif (event.key in (pygame.K_j, pygame.K_k) and p.attack_cd <= 0
                              and not p.haki_locked
                              and (event.key != pygame.K_k or p.haki >= 25)):
                            p.attack_cd = .30 if event.key == pygame.K_j else .55
                            self.sounds.play("punch")
                            mode = self.attack_mode()
                            if self.enemy.attack_windup > 0 and math.hypot(p.x-self.enemy.x, p.y-self.enemy.y) < 180:
                                self.trigger_haki_clash()
                            if event.key == pygame.K_j:
                                self.burst(p.x+p.facing*35, p.y-22, self.attack_color(mode), 5)
                                if math.hypot(p.x-self.enemy.x, p.y-self.enemy.y) < 110:
                                    self.hit_enemy(mode=mode)
                            else:
                                speed = 760 if mode == "gear5" else (680 if mode == "gear4" else 570)
                                p.haki = max(0, p.haki-25)
                                p.haki_regen_delay = 1.1
                                if p.haki == 0:
                                    p.haki_locked = True
                                # Raise the arm anchor to Luffy's hand level.
                                shot = {"origin_x":p.x+p.facing*12, "origin_y":p.y-34,
                                        "direction":p.facing, "reach":0.0, "speed":speed,
                                        "max_reach":min(430, abs(self.enemy.x-p.x)+80),
                                        "mode":mode, "hit":False, "returning":False}
                                self.shots.append(shot)
            if self.state == "playing":
                self.update(dt)
            elif self.state == "menu":
                # idle ambient particles
                self.update_particles(dt)
            self.draw()
        pygame.quit()

    def update_particles(self, dt: float) -> None:
        for part in self.particles[:]:
            part["x"] += part["vx"] * dt
            part["y"] += part["vy"] * dt
            part["life"] -= dt
            if part["life"] <= 0:
                self.particles.remove(part)


if __name__ == "__main__":
    try:
        Game().run()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit(0)
