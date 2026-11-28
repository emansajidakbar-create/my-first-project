import pygame
import random
import math
import struct
import io
import threading
import subprocess
import platform

# Initialize Pygame & Safe Audio Mixer
try:
    pygame.mixer.pre_init(44100, -16, 1, 512)
    pygame.init()
    AUDIO_OK = pygame.mixer.get_init() is not None
except Exception:
    pygame.init()
    AUDIO_OK = False

BASE_W, BASE_H = 940, 660
screen = pygame.display.set_mode((BASE_W, BASE_H))
pygame.display.set_caption("Sky Guardian 2026: Tactical Fighter Jet")
clock = pygame.time.Clock()

# Colors
WHITE = (255, 255, 255)
BLACK = (14, 16, 22)
RED = (235, 55, 55)
GREEN = (50, 225, 95)
BLUE = (50, 155, 255)
YELLOW = (255, 225, 50)
ORANGE = (255, 135, 30)
CYAN = (0, 240, 255)
PURPLE = (175, 50, 210)

# Fonts
font_xl = pygame.font.SysFont("arial", 42, bold=True)
font_lg = pygame.font.SysFont("arial", 28, bold=True)
font_md = pygame.font.SysFont("arial", 20, bold=True)
font_sm = pygame.font.SysFont("arial", 16, bold=True)

# --- OFFLINE VOICE-OVER ANNOUNCER ---
def speak_voice(text):
    def _run():
        try:
            if platform.system() == "Windows":
                cmd = f'PowerShell -Command "Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak(\'{text}\')"'
                subprocess.run(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif platform.system() == "Darwin":
                subprocess.run(["say", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
    threading.Thread(target=_run, daemon=True).start()

# --- SYNTHETIC RETRO AUDIO ENGINE ---
class DummySound:
    def play(self): pass

def generate_sound(freq_start, freq_end, duration, noise=False, volume=0.3):
    if not AUDIO_OK:
        return DummySound()
    try:
        sample_rate = 44100
        n_samples = int(sample_rate * duration)
        buf = io.BytesIO()
        buf.write(b'RIFF')
        buf.write(struct.pack('<I', 36 + n_samples * 2))
        buf.write(b'WAVEfmt ')
        buf.write(struct.pack('<IHHIIHH', 16, 1, 1, sample_rate, sample_rate * 2, 2, 16))
        buf.write(b'data')
        buf.write(struct.pack('<I', n_samples * 2))
        for i in range(n_samples):
            t = i / n_samples
            freq = freq_start + (freq_end - freq_start) * t
            val = math.sin(2 * math.pi * freq * (i / sample_rate))
            if noise:
                val = (val * 0.35) + (random.uniform(-1, 1) * 0.65)
            envelope = 1.0 - t
            sample = int(val * envelope * volume * 32767)
            buf.write(struct.pack('<h', max(-32768, min(32767, sample))))
        buf.seek(0)
        return pygame.mixer.Sound(buf)
    except Exception:
        return DummySound()

SND_SHOOT = generate_sound(900, 240, 0.10, noise=False, volume=0.18)
SND_MISSILE = generate_sound(300, 950, 0.30, noise=True, volume=0.28)
SND_EXPLOSION = generate_sound(140, 25, 0.45, noise=True, volume=0.45)
SND_HEAL = generate_sound(440, 980, 0.25, noise=False, volume=0.3)
SND_HIT = generate_sound(210, 75, 0.13, noise=True, volume=0.25)
SND_GIFT = generate_sound(520, 1120, 0.45, noise=False, volume=0.35)

# --- VISUAL EFFECTS & ENTITIES ---
class Particle:
    def __init__(self, x, y, color=ORANGE):
        self.x, self.y = x, y
        self.vx = random.uniform(-5.5, 5.5)
        self.vy = random.uniform(-5.5, 5.5)
        self.life = random.randint(18, 34)
        self.color = color

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1

    def draw(self, surf):
        if self.life > 0:
            pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), max(2, self.life // 5))

def draw_fighter_jet(surf, x, y, color, is_player=True, scale=1.0, shield=False):
    w, h = int(42 * scale), int(52 * scale)
    if is_player:
        pts = [
            (x, y - h // 2), (x + w // 2, y + h // 3), (x + w // 6, y + h // 3),
            (x + w // 4, y + h // 2), (x - w // 4, y + h // 2), (x - w // 6, y + h // 3),
            (x - w // 2, y + h // 3)
        ]
        pygame.draw.polygon(surf, color, pts)
        pygame.draw.polygon(surf, WHITE, pts, 2)
        pygame.draw.ellipse(surf, (180, 245, 255), (x - 5 * scale, y - 10 * scale, 10 * scale, 18 * scale))
        flame = random.randint(12, 24)
        pygame.draw.polygon(surf, ORANGE, [(x - 7, y + h // 2), (x + 7, y + h // 2), (x, y + h // 2 + flame)])
        pygame.draw.polygon(surf, YELLOW, [(x - 4, y + h // 2), (x + 4, y + h // 2), (x, y + h // 2 + flame // 2)])
        if shield:
            pygame.draw.circle(surf, CYAN, (int(x), int(y)), int(38 * scale), 2)
    else:
        pts = [
            (x, y + h // 2), (x + w // 2, y - h // 3), (x + w // 6, y - h // 3),
            (x + w // 4, y - h // 2), (x - w // 4, y - h // 2), (x - w // 6, y - h // 3),
            (x - w // 2, y - h // 3)
        ]
        pygame.draw.polygon(surf, color, pts)
        pygame.draw.polygon(surf, BLACK, pts, 2)
        pygame.draw.ellipse(surf, YELLOW, (x - 4 * scale, y - 5 * scale, 8 * scale, 14 * scale))

def draw_durbeen_scanner(surf, enemy):
    ex, ey = int(enemy["x"]), int(enemy["y"])
    pygame.draw.circle(surf, CYAN, (ex, ey), 33, 1)
    pygame.draw.line(surf, CYAN, (ex - 39, ey), (ex - 27, ey), 2)
    pygame.draw.line(surf, CYAN, (ex + 27, ey), (ex + 39, ey), 2)
    pygame.draw.rect(surf, RED, (ex - 22, ey - 37, 44, 5))
    pygame.draw.rect(surf, GREEN, (ex - 22, ey - 37, 44 * max(0, enemy["hp"] / enemy["max_hp"]), 5))

def draw_state_plane(surf, x, y):
    pygame.draw.ellipse(surf, WHITE, (x - 22, y - 56, 44, 112))
    pygame.draw.polygon(surf, BLUE, [(x - 78, y + 5), (x + 78, y + 5), (x + 22, y - 16), (x - 22, y - 16)])
    pygame.draw.polygon(surf, GREEN, [(x - 30, y + 46), (x + 30, y + 46), (x, y + 30)])
    pygame.draw.ellipse(surf, BLACK, (x - 8, y - 40, 16, 20))
    pygame.draw.circle(surf, (100, 220, 255), (int(x), int(y)), 78, 1)

def draw_environment(surf, level, scroll_y, aw, ah):
    if level == 1:
        # LEVEL 1: DESERT CANYONS
        surf.fill((218, 175, 110))
        for i in range(-1, 6):
            y = (i * 150 + scroll_y) % (ah + 150) - 150
            pygame.draw.ellipse(surf, (196, 150, 84), (80, y, 320, 85))
            pygame.draw.ellipse(surf, (230, 190, 130), (520, y + 65, 350, 80))
            pygame.draw.circle(surf, (158, 112, 54), (120, y + 40), 14)
    elif level == 2:
        # LEVEL 2: SNOWY MOUNTAINS
        surf.fill((70, 110, 80))
        for i in range(-1, 5):
            y = (i * 200 + scroll_y) % (ah + 200) - 200
            pygame.draw.polygon(surf, (105, 110, 115), [(60, y + 180), (190, y), (320, y + 180)])
            pygame.draw.polygon(surf, WHITE, [(155, y + 50), (190, y), (225, y + 50)])
            pygame.draw.polygon(surf, (90, 95, 100), [(540, y + 220), (700, y + 20), (860, y + 220)])
            pygame.draw.polygon(surf, WHITE, [(655, y + 75), (700, y + 20), (745, y + 75)])
    elif level == 3:
        # LEVEL 3: DARK VOLCANIC STORM
        surf.fill((32, 28, 45))
        for i in range(-1, 6):
            y = (i * 160 + scroll_y) % (ah + 160) - 160
            pygame.draw.line(surf, (65, 55, 90), (0, y), (aw, y + 40), 3)
            pygame.draw.circle(surf, (95, 40, 45), (200 + (i * 130) % 550, y), 24)
    elif level == 4:
        # LEVEL 4: OCEAN & COASTLINE
        surf.fill((30, 100, 175))
        pygame.draw.rect(surf, (80, 150, 80), (0, 0, 140, ah))
        pygame.draw.rect(surf, (210, 195, 140), (130, 0, 20, ah))
        for i in range(-1, 8):
            y = (i * 100 + scroll_y) % (ah + 100) - 100
            pygame.draw.line(surf, (90, 165, 230), (260, y), (360, y), 3)
            pygame.draw.line(surf, (90, 165, 230), (620, y + 40), (740, y + 40), 3)

# --- MAIN GAME LOOP ---
def main():
    state = "MENU"  # MENU, GUIDE, PLAYING, MYSTERY_BOX, GAMEOVER, VICTORY
    level = 1
    scroll_y = 0
    shake_timer = 0
    score = 0
    combo = 1
    frame_count = 0

    upgrades = {"durbeen": False, "double_laser": False, "armor_boost": False}
    unlocked_gift_text = ""

    player_x, player_y = BASE_W // 2, BASE_H - 90
    max_hp, player_hp, lives = 100, 100, 1
    shoot_cd = 0
    missile_cd = 0

    bullets, missiles, enemy_bullets, enemies, health_orbs, particles = [], [], [], [], [], []
    start_ticks = 0
    kills = 0
    radar_base = None
    state_plane = None

    def get_arena_size():
        return (1140, 800) if upgrades["durbeen"] else (BASE_W, BASE_H)

    def setup_level(lvl):
        nonlocal player_x, player_y, max_hp, player_hp, lives, kills, radar_base, state_plane, missile_cd, combo
        aw, ah = get_arena_size()
        player_x, player_y = aw // 2, ah - 90
        bullets.clear()
        missiles.clear()
        enemy_bullets.clear()
        enemies.clear()
        health_orbs.clear()
        particles.clear()
        kills = 0
        combo = 1
        missile_cd = 0
        radar_base = None
        state_plane = None

        max_hp = 150 if upgrades["armor_boost"] else 100
        player_hp = max_hp
        lives = 3 if lvl == 3 else 1

        if lvl == 2:
            radar_base = {"x": aw // 2, "y": 115, "hp": 250, "max_hp": 250, "dir": 2.2}
        elif lvl == 4:
            state_plane = {"x": aw // 2, "y": ah - 180, "hp": 380, "max_hp": 380, "dir": 1.2}

    def open_mystery_box():
        nonlocal unlocked_gift_text
        locked = [k for k, v in upgrades.items() if not v]
        if locked:
            choice = random.choice(locked)
            upgrades[choice] = True
            if choice == "durbeen":
                unlocked_gift_text = "DURBEEN (Tactical Zoom + Enemy HP Scanner) UNLOCKED!"
            elif choice == "double_laser":
                unlocked_gift_text = "TWIN LASER CANNONS UNLOCKED!"
            elif choice == "armor_boost":
                unlocked_gift_text = "TITANIUM ARMOR (+50 MAX HEALTH) UNLOCKED!"
        else:
            unlocked_gift_text = "FULL SYSTEM OVERCHARGE GRANTED!"
        SND_GIFT.play()
        speak_voice("Mission Complete. Mystery Box Gift Unlocked!")

    running = True
    while running:
        clock.tick(60)
        frame_count += 1
        scroll_y = (scroll_y + 3.5) % 1000
        aw, ah = get_arena_size()
        arena = pygame.Surface((aw, ah))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if state == "MENU" and event.key == pygame.K_RETURN:
                    level = 1
                    score = 0
                    upgrades = {"durbeen": False, "double_laser": False, "armor_boost": False}
                    setup_level(level)
                    state = "GUIDE"
                    speak_voice("Mission 1 Briefing. Survive the desert for 1 minute.")

                elif state == "GUIDE" and event.key == pygame.K_SPACE:
                    start_ticks = pygame.time.get_ticks()
                    state = "PLAYING"

                elif state == "MYSTERY_BOX" and event.key == pygame.K_SPACE:
                    level += 1
                    setup_level(level)
                    state = "GUIDE"
                    speak_voice(f"Mission {level} Briefing.")

                # Checkpoint Retry: Retry SAME level on failure
                elif state == "GAMEOVER" and event.key == pygame.K_r:
                    setup_level(level)
                    state = "GUIDE"
                    speak_voice(f"Retrying Mission {level}.")

                # Full Restart: After completing Level 4 (Victory), restart from Level 1
                elif state == "VICTORY" and event.key == pygame.K_r:
                    level = 1
                    score = 0
                    upgrades = {"durbeen": False, "double_laser": False, "armor_boost": False}
                    setup_level(level)
                    state = "GUIDE"
                    speak_voice("New Campaign Started. Mission 1.")

                # Launch Homing Missile ('M' Key)
                elif state == "PLAYING" and event.key == pygame.K_m and missile_cd == 0:
                    missiles.append({"x": player_x, "y": player_y - 30, "vy": -9})
                    missile_cd = 240
                    SND_MISSILE.play()
                    speak_voice("Homing Missile Launched!")

                # Demo Skip Key ('N')
                elif state == "PLAYING" and event.key == pygame.K_n:
                    if level < 4:
                        open_mystery_box()
                        state = "MYSTERY_BOX"
                    else:
                        state = "VICTORY"
                        speak_voice("Congratulations! All 4 missions completed!")

        # --- MENU ---
        if state == "MENU":
            screen.fill(BLACK)
            t1 = font_xl.render("SKY GUARDIAN 2026: TACTICAL JET", True, YELLOW)
            t2 = font_md.render("WASD/Arrows: Fly | SPACE: Fire | M: Homing Missile | N: Demo Skip", True, WHITE)
            t3 = font_lg.render("Press ENTER to Launch Mission 1", True, GREEN)
            t4 = font_sm.render("Developed by Sohail Hassan | 4-Mission Checkpoint Edition", True, CYAN)
            screen.blit(t1, (BASE_W // 2 - t1.get_width() // 2, 180))
            screen.blit(t2, (BASE_W // 2 - t2.get_width() // 2, 270))
            screen.blit(t3, (BASE_W // 2 - t3.get_width() // 2, 355))
            screen.blit(t4, (BASE_W // 2 - t4.get_width() // 2, 560))

        # --- GUIDE ---
        elif state == "GUIDE":
            screen.fill((18, 24, 34))
            guides = {
                1: ("MISSION 1: DESERT SURVIVAL",
                    ["- Environment: Scorching Desert Canyons",
                     "- Objective: Survive enemy airwaves for 1 Minute (60s).",
                     "- Tip: Press 'M' to fire a Homing Missile when charged!"]),
                2: ("MISSION 2: MOUNTAIN STRIKE",
                    ["- Environment: Snow-Capped Mountains",
                     "- Objective: Destroy 10 Enemy Jets AND the Enemy Radar Base.",
                     "- Checkpoint: If defeated here, you retry Mission 2 directly!"]),
                3: ("MISSION 3: STORM ASSAULT",
                    ["- Environment: Dark Volcanic Storm",
                     "- Objective: Defeat 12 Heavy Armored Jets (You have 3 Lives!).",
                     "- Special: Collect Green Health Orbs dropped by defeated enemies."]),
                4: ("MISSION 4: VIP STATE PLANE ESCORT",
                    ["- Environment: Coastal Ocean Airspace",
                     "- Objective: Protect yourself AND the State Plane for 40 Seconds.",
                     "- Upgrade: VIP State Plane has Reinforced Armor & Auto-Repair!"])
            }
            title, lines = guides[level]
            pygame.draw.rect(screen, (30, 40, 58), (85, 115, BASE_W - 170, 390), border_radius=12)
            pygame.draw.rect(screen, CYAN, (85, 115, BASE_W - 170, 390), 2, border_radius=12)
            screen.blit(font_lg.render(title, True, ORANGE), (125, 145))
            for idx, line in enumerate(lines):
                screen.blit(font_md.render(line, True, WHITE), (125, 220 + idx * 48))
            prompt = font_lg.render("Press SPACE to Launch Fighter Jet", True, GREEN)
            screen.blit(prompt, (BASE_W // 2 - prompt.get_width() // 2, 425))

        # --- PLAYING ---
        elif state == "PLAYING":
            draw_environment(arena, level, scroll_y, aw, ah)
            elapsed = (pygame.time.get_ticks() - start_ticks) // 1000

            keys = pygame.key.get_pressed()
            spd = 6.5
            if (keys[pygame.K_LEFT] or keys[pygame.K_a]) and player_x > 35:
                player_x -= spd
            if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) and player_x < aw - 35:
                player_x += spd
            if (keys[pygame.K_UP] or keys[pygame.K_w]) and player_y > 45:
                player_y -= spd
            if (keys[pygame.K_DOWN] or keys[pygame.K_s]) and player_y < ah - 45:
                player_y += spd

            if shoot_cd > 0:
                shoot_cd -= 1
            if missile_cd > 0:
                missile_cd -= 1

            if keys[pygame.K_SPACE] and shoot_cd == 0:
                if upgrades["double_laser"]:
                    bullets.append([player_x - 14, player_y - 20])
                    bullets.append([player_x + 14, player_y - 20])
                else:
                    bullets.append([player_x, player_y - 25])
                SND_SHOOT.play()
                shoot_cd = 11

            # Spawn Enemies
            spawn_rate = 0.022 if level == 4 else (0.038 if level == 3 else 0.032)
            if random.random() < spawn_rate:
                ex = random.randint(60, aw - 60)
                if level == 3:
                    enemies.append({"x": ex, "y": -30, "hp": 60, "max_hp": 60, "speed": 2.6, "heavy": True, "st": 45})
                elif level == 4:
                    enemies.append({"x": ex, "y": -30, "hp": 20, "max_hp": 20, "speed": 2.8, "heavy": False, "st": 90})
                else:
                    enemies.append({"x": ex, "y": -30, "hp": 20, "max_hp": 20, "speed": 3.6, "heavy": False, "st": 65})

            # Radar Base (Level 2)
            if level == 2 and radar_base and radar_base["hp"] > 0:
                radar_base["x"] += radar_base["dir"]
                if radar_base["x"] < 120 or radar_base["x"] > aw - 120:
                    radar_base["dir"] *= -1
                rx, ry = radar_base["x"], radar_base["y"]
                pygame.draw.rect(arena, (55, 55, 65), (rx - 48, ry - 25, 96, 50))
                pygame.draw.circle(arena, RED, (rx, ry), 16)
                pygame.draw.rect(arena, RED, (rx - 48, ry - 38, 96, 8))
                pygame.draw.rect(arena, GREEN, (rx - 48, ry - 38, 96 * (radar_base["hp"] / radar_base["max_hp"]), 8))

            # State Plane (Level 4)
            if level == 4 and state_plane:
                state_plane["x"] += state_plane["dir"]
                if state_plane["x"] < 200 or state_plane["x"] > aw - 200:
                    state_plane["dir"] *= -1
                if frame_count % 180 == 0 and state_plane["hp"] < state_plane["max_hp"]:
                    state_plane["hp"] = min(state_plane["max_hp"], state_plane["hp"] + 5)

                draw_state_plane(arena, state_plane["x"], state_plane["y"])
                pygame.draw.rect(arena, RED, (state_plane["x"] - 45, state_plane["y"] + 60, 90, 8))
                pygame.draw.rect(arena, CYAN, (state_plane["x"] - 45, state_plane["y"] + 60, 90 * (state_plane["hp"] / state_plane["max_hp"]), 8))
                if state_plane["hp"] <= 0:
                    SND_EXPLOSION.play()
                    speak_voice("State Plane destroyed. Mission 4 Failed.")
                    state = "GAMEOVER"

            # Homing Missiles ('M' Key)
            for m in missiles[:]:
                target = enemies[0] if enemies else (radar_base if (level == 2 and radar_base and radar_base["hp"] > 0) else None)
                if target:
                    dx = target["x"] - m["x"]
                    m["x"] += max(-6, min(6, dx * 0.12))
                m["y"] += m["vy"]
                pygame.draw.rect(arena, CYAN, (m["x"] - 4, m["y"] - 14, 8, 22))
                particles.append(Particle(m["x"], m["y"] + 10, WHITE))

                hit_something = False
                if level == 2 and radar_base and radar_base["hp"] > 0:
                    if abs(m["x"] - radar_base["x"]) < 52 and abs(m["y"] - radar_base["y"]) < 30:
                        radar_base["hp"] -= 90
                        hit_something = True
                        if radar_base["hp"] <= 0:
                            speak_voice("Enemy Radar Base Destroyed!")

                for e in enemies[:]:
                    if abs(m["x"] - e["x"]) < 35 and abs(m["y"] - e["y"]) < 35:
                        e["hp"] -= 100
                        hit_something = True
                        if e["hp"] <= 0:
                            kills += 1
                            score += 150 * combo
                            combo = min(5, combo + 1)
                            if level == 3:
                                health_orbs.append([e["x"], e["y"]])
                            enemies.remove(e)
                        break

                if hit_something or m["y"] < 0:
                    if hit_something:
                        SND_EXPLOSION.play()
                        shake_timer = 16
                        for _ in range(28):
                            particles.append(Particle(m["x"], m["y"], CYAN))
                    missiles.remove(m)

            # Standard Bullets
            for b in bullets[:]:
                b[1] -= 12
                pygame.draw.rect(arena, YELLOW, (b[0] - 3, b[1] - 10, 6, 15))
                if b[1] < 0:
                    bullets.remove(b)
                    continue

                if level == 2 and radar_base and radar_base["hp"] > 0:
                    if abs(b[0] - radar_base["x"]) < 48 and abs(b[1] - radar_base["y"]) < 26:
                        radar_base["hp"] -= 10
                        SND_HIT.play()
                        if b in bullets: bullets.remove(b)
                        if radar_base["hp"] <= 0:
                            SND_EXPLOSION.play()
                            shake_timer = 16
                            score += 500
                            speak_voice("Enemy Radar Base Destroyed!")
                            for _ in range(28):
                                particles.append(Particle(radar_base["x"], radar_base["y"], ORANGE))
                        continue

                for e in enemies[:]:
                    if abs(b[0] - e["x"]) < 26 and abs(b[1] - e["y"]) < 26:
                        e["hp"] -= 20
                        SND_HIT.play()
                        if b in bullets: bullets.remove(b)
                        if e["hp"] <= 0:
                            SND_EXPLOSION.play()
                            shake_timer = 10
                            kills += 1
                            score += 100 * combo
                            combo = min(5, combo + 1)
                            for _ in range(20):
                                particles.append(Particle(e["x"], e["y"], ORANGE))
                            if level == 3:
                                health_orbs.append([e["x"], e["y"]])
                            enemies.remove(e)
                        break

            # Enemies
            for e in enemies[:]:
                e["y"] += e["speed"]
                e["st"] -= 1
                if e["st"] <= 0:
                    enemy_bullets.append([e["x"], e["y"] + 24])
                    e["st"] = 95 if level == 4 else (55 if e["heavy"] else 75)

                draw_fighter_jet(arena, e["x"], e["y"], PURPLE if e["heavy"] else RED, False, 1.3 if e["heavy"] else 1.0)
                if upgrades["durbeen"]:
                    draw_durbeen_scanner(arena, e)

                if abs(e["x"] - player_x) < 32 and abs(e["y"] - player_y) < 34:
                    player_hp -= 30
                    combo = 1
                    SND_EXPLOSION.play()
                    shake_timer = 14
                    enemies.remove(e)
                    continue

                if level == 4 and state_plane and abs(e["x"] - state_plane["x"]) < 52 and abs(e["y"] - state_plane["y"]) < 48:
                    state_plane["hp"] -= 15
                    SND_EXPLOSION.play()
                    shake_timer = 10
                    enemies.remove(e)
                    continue

                if e["y"] > ah + 40:
                    enemies.remove(e)

            # Enemy Bullets
            for eb in enemy_bullets[:]:
                eb[1] += 6 if level == 4 else 7
                pygame.draw.circle(arena, (255, 80, 80), (int(eb[0]), int(eb[1])), 5)
                if abs(eb[0] - player_x) < 22 and abs(eb[1] - player_y) < 24:
                    player_hp -= 12 if level == 4 else (25 if level == 3 else 15)
                    combo = 1
                    SND_HIT.play()
                    enemy_bullets.remove(eb)
                    continue
                if level == 4 and state_plane and abs(eb[0] - state_plane["x"]) < 42 and abs(eb[1] - state_plane["y"]) < 42:
                    state_plane["hp"] -= 6
                    SND_HIT.play()
                    enemy_bullets.remove(eb)
                    continue
                if eb[1] > ah:
                    enemy_bullets.remove(eb)

            # Health Orbs (Level 3)
            for orb in health_orbs[:]:
                orb[1] += 2.6
                pygame.draw.circle(arena, GREEN, (int(orb[0]), int(orb[1])), 13)
                pygame.draw.line(arena, WHITE, (orb[0] - 6, orb[1]), (orb[0] + 6, orb[1]), 3)
                pygame.draw.line(arena, WHITE, (orb[0], orb[1] - 6), (orb[0], orb[1] + 6), 3)
                if abs(orb[0] - player_x) < 36 and abs(orb[1] - player_y) < 36:
                    player_hp = min(max_hp, player_hp + 35)
                    SND_HEAL.play()
                    health_orbs.remove(orb)
                elif orb[1] > ah:
                    health_orbs.remove(orb)

            for p in particles[:]:
                p.update()
                p.draw(arena)
                if p.life <= 0:
                    particles.remove(p)

            draw_fighter_jet(arena, player_x, player_y, BLUE, True, 1.0, shield=upgrades["armor_boost"])

            scaled_surf = pygame.transform.smoothscale(arena, (BASE_W, BASE_H))
            ox = random.randint(-6, 6) if shake_timer > 0 else 0
            oy = random.randint(-6, 6) if shake_timer > 0 else 0
            if shake_timer > 0:
                shake_timer -= 1
            screen.blit(scaled_surf, (ox, oy))

            if player_hp <= 0:
                lives -= 1
                SND_EXPLOSION.play()
                shake_timer = 16
                if lives > 0:
                    player_hp = max_hp
                    speak_voice("Warning! Backup life active.")
                else:
                    speak_voice(f"Jet destroyed. Mission {level} Failed.")
                    state = "GAMEOVER"

            # HUD Bar
            pygame.draw.rect(screen, (18, 18, 24), (0, 0, BASE_W, 44))
            pygame.draw.rect(screen, RED, (14, 12, 140, 20))
            pygame.draw.rect(screen, GREEN, (14, 12, 140 * max(0, player_hp / max_hp), 20))
            m_status = "MISSILE [M]: READY" if missile_cd == 0 else f"MISSILE: {missile_cd // 60 + 1}s"
            d_tag = " | DURBEEN" if upgrades["durbeen"] else ""
            screen.blit(font_sm.render(f"HP:{max(0, player_hp)} | Lives:{lives} | {m_status}{d_tag}", True, WHITE), (165, 13))

            # Mission Win Conditions
            if level == 1:
                rem = max(0, 60 - elapsed)
                obj = f"SCORE:{score} | LVL 1 (Desert) - Survive: {rem}s"
                if rem == 0:
                    open_mystery_box()
                    state = "MYSTERY_BOX"
            elif level == 2:
                r_stat = "DESTROYED" if (radar_base and radar_base["hp"] <= 0) else "ACTIVE"
                obj = f"SCORE:{score} | LVL 2 - Jets:{kills}/10 | Radar:{r_stat}"
                if kills >= 10 and radar_base["hp"] <= 0:
                    open_mystery_box()
                    state = "MYSTERY_BOX"
            elif level == 3:
                obj = f"SCORE:{score} | LVL 3 (Storm) - Heavy Jets: {kills}/12"
                if kills >= 12:
                    open_mystery_box()
                    state = "MYSTERY_BOX"
            elif level == 4:
                rem = max(0, 40 - elapsed)
                obj = f"SCORE:{score} | LVL 4 (Escort) - VIP HP:{state_plane['hp']} | {rem}s"
                if rem == 0:
                    state = "VICTORY"
                    speak_voice("Victory! All 4 missions completed!")

            obj_surf = font_sm.render(obj, True, YELLOW)
            screen.blit(obj_surf, (BASE_W - obj_surf.get_width() - 14, 13))

        # --- MYSTERY BOX ---
        elif state == "MYSTERY_BOX":
            screen.fill((25, 18, 42))
            pygame.draw.rect(screen, ORANGE, (BASE_W // 2 - 70, 160, 140, 110), border_radius=12)
            pygame.draw.rect(screen, YELLOW, (BASE_W // 2 - 70, 205, 140, 20))
            pygame.draw.rect(screen, YELLOW, (BASE_W // 2 - 10, 160, 20, 110))
            t1 = font_lg.render(f"MISSION {level} COMPLETE! MYSTERY BOX OPENED:", True, GREEN)
            t2 = font_md.render(unlocked_gift_text, True, CYAN)
            t3 = font_md.render(f"Press SPACE to Start Mission {level + 1}", True, WHITE)
            screen.blit(t1, (BASE_W // 2 - t1.get_width() // 2, 100))
            screen.blit(t2, (BASE_W // 2 - t2.get_width() // 2, 320))
            screen.blit(t3, (BASE_W // 2 - t3.get_width() // 2, 400))

        # --- GAMEOVER (CHECKPOINT RETRY SAME LEVEL) ---
        elif state == "GAMEOVER":
            screen.fill((40, 10, 10))
            t1 = font_xl.render(f"MISSION {level} FAILED", True, RED)
            t2 = font_md.render(f"Checkpoint Saved! Press 'R' to Retry Mission {level}", True, WHITE)
            screen.blit(t1, (BASE_W // 2 - t1.get_width() // 2, 250))
            screen.blit(t2, (BASE_W // 2 - t2.get_width() // 2, 330))

        # --- VICTORY (RESTART FROM LEVEL 1) ---
        elif state == "VICTORY":
            screen.fill((10, 45, 25))
            t1 = font_xl.render("VICTORY - ALL 4 MISSIONS CLEARED!", True, GREEN)
            t2 = font_md.render(f"Final Score: {score} | State Plane Escorted Safely!", True, WHITE)
            t3 = font_md.render("Press 'R' to Start Again from Mission 1", True, YELLOW)
            screen.blit(t1, (BASE_W // 2 - t1.get_width() // 2, 220))
            screen.blit(t2, (BASE_W // 2 - t2.get_width() // 2, 300))
            screen.blit(t3, (BASE_W // 2 - t3.get_width() // 2, 370))

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()