import pygame
import math
import random
import json
import os

pygame.init()

screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
W, H = screen.get_size()
pygame.display.set_caption("MiniCraft 3D")

print("ОКНО ИГРЫ СОЗДАНО", flush=True)

clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 22)

# Цвета блоков
COLORS = {
    "grass": (75, 175, 65),
    "dirt": (125, 80, 45),
    "stone": (125, 130, 135),
    "wood": (110, 70, 35),
    "leaves": (35, 125, 45),
    "sand": (225, 205, 130),
    "water": (45, 110, 220),
    "coal": (35, 35, 35),
    "iron": (190, 150, 120),
    "diamond": (40, 230, 220),
    "glass": (150, 220, 235),
    "brick": (165, 75, 55),
    "table": (145, 95, 50),
    "chair": (175, 120, 65),
    "bed": (190, 70, 90),
    "gold": (235, 190, 35), "snow": (235, 245, 255),
    "door": (125, 75, 35), "portal": (135, 55, 210), "cactus": (45, 145, 75)
}

# Инвентарь игрока
inventory = {
    "coal": 0,
    "iron": 0,
    "diamond": 0,
    "stone": 0,
    "wood": 0,
    "dirt": 0,
    "planks": 0,
    "sticks": 0,
    "glass": 0,
    "brick": 0,
    "table": 0,
    "chair": 0,
    "bed": 0,
    "sword": 1,
    "gold": 0, "meat": 0, "armor": 0, "shield": 0,
    "door": 0, "portal": 0, "snow": 0, "cactus": 0
}

selected_block = "dirt"

# Создаём мир
world = {}

random.seed(12)

for x in range(96):
    for z in range(96):
        height = 4 + int(
            2 * math.sin(x * 0.22) +
            2 * math.cos(z * 0.19) +
            math.sin((x + z) * 0.15)
        )

        height = max(1, height)

        for y in range(height):
            if y == height - 1:
                block = "grass"
            elif y < 2:
                block = "stone"
            else:
                block = "dirt"

            world[(x, y, z)] = block

# Пещеры и руды
for x in range(2, 94):
    for z in range(2, 94):
        for y in range(1, 3):
            pos = (x, y, z)

            if pos not in world or world[pos] != "stone":
                continue

            # Пещеры
            cave = (
                math.sin(x * 0.7 + z * 0.4 + y) +
                math.cos(z * 0.8 - x * 0.3)
            )

            if cave > 1.25:
                del world[pos]
                continue

            # Руды
            r = random.random()

            if y == 1 and r < 0.035:
                world[pos] = "diamond"
            elif r < 0.13:
                world[pos] = "iron"
            elif r < 0.28:
                world[pos] = "coal"

# Пустыня
for x in range(70, 96):
    for z in range(96):
        for y in range(20):
            pos = (x, y, z)
            if pos in world and world[pos] == "grass":
                world[pos] = "sand"

# Снежная область и золотая руда.
surface_heights = {}
for bx, by, bz in world:
    surface_heights[(bx, bz)] = max(by, surface_heights.get((bx, bz), -1))
for (bx, by, bz), block in list(world.items()):
    if by == surface_heights.get((bx, bz)) and bz >= 72 and block == "grass":
        world[(bx, by, bz)] = "snow"
for x in range(2, 94):
    for z in range(2, 94):
        for y in range(1, 4):
            pos = (x, y, z)
            if world.get(pos) == "stone" and random.random() < 0.045:
                world[pos] = "gold"

# Озеро
for x in range(13, 19):
    for z in range(13, 19):
        if (x - 16) ** 2 + (z - 16) ** 2 <= 9:
            ground = max(
                y for (bx, y, bz) in world
                if bx == x and bz == z
            )
            del world[(x, ground, z)]
            world[(x, ground + 1, z)] = "water"

# Деревья
for x, z in [(3, 4), (10, 5), (6, 12)]:
    ground = max(
        y for (bx, y, bz) in world
        if bx == x and bz == z
    ) + 1

    for y in range(ground, ground + 3):
        world[(x, y, z)] = "wood"

    for dx in range(-1, 2):
        for dz in range(-1, 2):
            for dy in range(2):
                pos = (x + dx, ground + 2 + dy, z + dz)
                if pos not in world:
                    world[pos] = "leaves"

# Дополнительные деревья в большом мире
for _ in range(110):
    tx = random.randint(4, 66)
    tz = random.randint(4, 94)
    if (tx, tz) in [(3, 4), (10, 5), (6, 12)]:
        continue
    ground_blocks = [y for (bx, y, bz) in world if bx == tx and bz == tz]
    if not ground_blocks:
        continue
    ground = max(ground_blocks) + 1
    # Не ставим деревья в озеро и на воду
    if world.get((tx, ground - 1, tz)) != "grass":
        continue
    for y in range(ground, ground + 3):
        world[(tx, y, tz)] = "wood"
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            for dy in range(2):
                pos = (tx + dx, ground + 2 + dy, tz + dz)
                if pos not in world:
                    world[pos] = "leaves"

# Камера
px, py, pz = 8.0, 6.0, -4.0
yaw = 0.0
pitch = 0.0
velocity_y = 0.0
player_health = 100
day_clock = 0.0
SAVE_FILE = "minicraft_save.json"
last_save_time = 0
weather = "clear"
weather_timer = 0.0
tamed_wolves = 0
inventory_page = 0
portal_world = 0

def save_game():
    """Сохраняет мир и прогресс в локальный JSON-файл."""
    try:
        data = {
            "world": [[x, y, z, block] for (x, y, z), block in world.items()],
            "inventory": inventory,
            "player": [px, py, pz, yaw, pitch],
            "health": player_health,
            "day_clock": day_clock,
            "mobs": mobs,
            "weather": weather,
            "tamed_wolves": tamed_wolves
        }
        with open(SAVE_FILE, "w", encoding="utf-8") as save_file:
            json.dump(data, save_file, ensure_ascii=False)
        return True
    except Exception as error:
        print("Не удалось сохранить мир:", error, flush=True)
        return False

def load_game():
    """Загружает последнее сохранение, если оно существует."""
    global world, px, py, pz, yaw, pitch, player_health, day_clock, mobs, weather, tamed_wolves
    try:
        if not os.path.exists(SAVE_FILE):
            return
        with open(SAVE_FILE, "r", encoding="utf-8") as save_file:
            data = json.load(save_file)
        saved_world = {}
        for x, y, z, block in data.get("world", []):
            if block in COLORS:
                saved_world[(int(x), int(y), int(z))] = block
        if saved_world:
            world = saved_world
        for item, amount in data.get("inventory", {}).items():
            if item in inventory:
                inventory[item] = max(0, int(amount))
        player = data.get("player", [])
        if len(player) == 5:
            px, py, pz, yaw, pitch = map(float, player)
        player_health = max(1, min(100, int(data.get("health", 100))))
        day_clock = float(data.get("day_clock", 0.0))
        saved_mobs = data.get("mobs", [])
        if isinstance(saved_mobs, list):
            mobs = [m for m in saved_mobs if isinstance(m, dict)]
        weather = data.get("weather", weather)
        tamed_wolves = int(data.get("tamed_wolves", tamed_wolves))
        print("Мир загружен!", flush=True)
    except Exception as error:
        print("Не удалось загрузить сохранение:", error, flush=True)

FOV = 500
actions = set()
touches = {}
joystick_center = (int(W * 0.13), int(H * 0.78))
joystick_radius = max(48, int(min(W, H) * 0.085))
joystick_vector = [0.0, 0.0]
joystick_finger = None
camera_touch = None
camera_last = None
dragging = False
last_mouse = None
mouse_button = None

# Грани куба
FACES = [
    ((0, 0, -1), [(0,0,0),(1,0,0),(1,1,0),(0,1,0)]),
    ((0, 0, 1), [(0,0,1),(0,1,1),(1,1,1),(1,0,1)]),
    ((-1, 0, 0), [(0,0,0),(0,1,0),(0,1,1),(0,0,1)]),
    ((1, 0, 0), [(1,0,0),(1,0,1),(1,1,1),(1,1,0)]),
    ((0, 1, 0), [(0,1,0),(1,1,0),(1,1,1),(0,1,1)]),
    ((0, -1, 0), [(0,0,0),(0,0,1),(1,0,1),(1,0,0)])
]

def project(point):
    x, y, z = point

    dx = x - px
    dy = y - py
    dz = z - pz

    sy = math.sin(yaw)
    cy = math.cos(yaw)
    sp = math.sin(pitch)
    cp = math.cos(pitch)

    horizontal = dx * sy + dz * cy

    depth = horizontal * cp + dy * sp
    side = dx * cy - dz * sy
    vertical = dy * cp - horizontal * sp

    if depth <= 0.15:
        return None

    sx = W / 2 + side * FOV / depth
    screen_y = H / 2 - vertical * FOV / depth

    return (int(sx), int(screen_y), depth)

def draw_world():
    # Рисуем только блоки рядом с игроком, не перебирая весь мир каждый кадр.
    faces_to_draw = []
    center_x, center_z = math.floor(px), math.floor(pz)
    render_radius = 17
    min_y = max(0, math.floor(py) - 12)
    max_y = min(32, math.floor(py) + 14)

    for bx in range(max(0, center_x - render_radius), min(96, center_x + render_radius + 1)):
        for bz in range(max(0, center_z - render_radius), min(96, center_z + render_radius + 1)):
            for by in range(min_y, max_y + 1):
                block = world.get((bx, by, bz))
                if block is None:
                    continue
                color = COLORS.get(block, (150, 150, 150))

                for normal, vertices in FACES:
                    nx, ny, nz = normal
                    if (bx + nx, by + ny, bz + nz) in world:
                        continue

                    center = (bx + 0.5 + nx * 0.5,
                              by + 0.5 + ny * 0.5,
                              bz + 0.5 + nz * 0.5)
                    if (nx * (px - center[0]) +
                        ny * (py - center[1]) +
                        nz * (pz - center[2])) <= 0:
                        continue

                    points = []
                    depths = []
                    for vx, vy, vz in vertices:
                        projected = project((bx + vx, by + vy, bz + vz))
                        if projected is None:
                            break
                        points.append((projected[0], projected[1]))
                        depths.append(projected[2])

                    if len(points) != 4:
                        continue
                    shade = 0.72 + ny * 0.22
                    face_color = tuple(min(255, int(c * shade)) for c in color)
                    faces_to_draw.append((sum(depths) / 4, points, face_color))

    faces_to_draw.sort(reverse=True, key=lambda face: face[0])
    for depth, points, face_color in faces_to_draw:
        pygame.draw.polygon(screen, face_color, points)
        pygame.draw.polygon(screen, (35, 35, 35), points, 1)

def ground_height(x, z):
    bx, bz = math.floor(x), math.floor(z)
    for y in range(32, -1, -1):
        if (bx, y, bz) in world:
            return y + 1
    return 2


# Автономный ИИ-строитель
builder_site = (22, 22)
site_x, site_z = builder_site

site_ground = max(
    ground_height(site_x + dx, site_z + dz)
    for dx in range(5)
    for dz in range(5)
)

builder_plan = []

for dx in range(5):
    for dz in range(5):
        if dx in (0, 4) or dz in (0, 4):
            for dy in range(2):
                if dz == 0 and dx == 2:
                    continue
                builder_plan.append(
                    (site_x + dx, site_ground + dy, site_z + dz)
                )

for dx in range(5):
    for dz in range(5):
        builder_plan.append(
            (site_x + dx, site_ground + 2, site_z + dz)
        )

builder = {
    "step": 0,
    "last_build": 0,
    "last_move": 0,
    "interval": 800,
    "x": float(site_x - 3),
    "z": float(site_z - 3),
    "speed": 0.035
}

# Враждебные мобы и мирные животные.
mobs = []
for mob_type, amount in (("zombie", 9), ("skeleton", 5), ("sheep", 8), ("pig", 6), ("cow", 5), ("wolf", 5)):
    for _ in range(amount):
        mx, mz = random.randint(5, 90), random.randint(5, 90)
        mobs.append({
            "type": mob_type, "x": float(mx), "z": float(mz),
            "hp": 3 if mob_type in ("zombie", "skeleton") else 2,
            "cooldown": 0, "wander": random.random() * math.tau
        })

mobs.append({"type": "boss", "x": 48.0, "z": 48.0, "hp": 35, "max_hp": 35, "cooldown": 0, "wander": 0.0})

load_game()

def update_mobs(dt):
    global player_health, px, py, pz
    for mob in mobs[:]:
        mob["cooldown"] = max(0, mob.get("cooldown", 0) - dt)
        dx, dz = px - mob["x"], pz - mob["z"]
        distance = math.hypot(dx, dz)
        hostile = mob["type"] in ("zombie", "skeleton", "boss")
        if hostile and distance < (18 if mob["type"] == "boss" else 11) and distance > 0.1:
            speed = 0.010 if mob["type"] == "boss" else (0.018 if mob["type"] == "zombie" else 0.012)
            mob["x"] += dx / distance * speed * dt * 60
            mob["z"] += dz / distance * speed * dt * 60
        elif mob["type"] == "tamed_wolf":
            if distance > 2.0:
                mob["x"] += dx / max(distance, 0.01) * 0.035 * dt * 60
                mob["z"] += dz / max(distance, 0.01) * 0.035 * dt * 60
        elif not hostile:
            mob["wander"] = mob.get("wander", 0) + dt * 0.35
            mob["x"] += math.cos(mob["wander"]) * 0.004 * dt * 60
            mob["z"] += math.sin(mob["wander"]) * 0.004 * dt * 60
        mob["x"] = max(1, min(94, mob["x"]))
        mob["z"] = max(1, min(94, mob["z"]))
        if hostile and distance < 1.5 and mob["cooldown"] <= 0:
            reduction = min(0.65, inventory.get("armor", 0) * 0.12 + inventory.get("shield", 0) * 0.18)
            damage = 18 if mob["type"] == "boss" else (8 if mob["type"] == "zombie" else 5)
            player_health = max(0, player_health - max(1, int(damage * (1 - reduction))))
            mob["cooldown"] = 1.3 if mob["type"] == "boss" else 1.1
            if player_health == 0:
                player_health = 100
                px, pz = 8.0, 8.0
                py = ground_height(px, pz) + 1.6
                print("Вы возродились!", flush=True)

def update_weather(dt):
    global weather, weather_timer
    weather_timer += dt
    if weather_timer > 38:
        weather_timer = 0
        weather = random.choice(("clear", "rain", "snow", "storm"))

def draw_weather():
    if weather == "clear":
        return
    for _ in range(65 if weather == "storm" else 35):
        x, y = random.randint(0, W), random.randint(0, H)
        if weather == "snow":
            pygame.draw.circle(screen, (245, 250, 255), (x, y), 2)
        else:
            pygame.draw.line(screen, (120, 175, 235), (x, y), (x - 5, y + 13), 2)

def tame_wolf():
    global tamed_wolves
    target, best = None, 3.0
    for mob in mobs:
        if mob.get("type") == "wolf":
            distance = math.hypot(mob["x"] - px, mob["z"] - pz)
            if distance < best:
                best, target = distance, mob
    if target and inventory.get("meat", 0) > 0:
        inventory["meat"] -= 1
        target["type"] = "tamed_wolf"
        tamed_wolves += 1
        print("Волк приручён и теперь следует за тобой!", flush=True)
    else:
        print("Нужны мясо и волк рядом.", flush=True)

def use_portal():
    global px, py, pz, portal_world
    for (bx, by, bz), block in list(world.items()):
        if block == "portal" and math.hypot(bx + 0.5 - px, bz + 0.5 - pz) < 2.2:
            portal_world = (portal_world + 1) % 3
            px, pz = ((12.0, 12.0) if portal_world == 1 else ((82.0, 82.0) if portal_world == 2 else (8.0, 8.0)))
            py = ground_height(px, pz) + 1.6
            print("Переход в другой мир!", flush=True)
            return
    print("Поставь портал и подойди к нему.", flush=True)

def attack_mob():
    target = None
    best = 2.8
    for mob in mobs:
        distance = math.hypot(mob["x"] - px, mob["z"] - pz)
        if distance < best:
            best, target = distance, mob
    if target is not None:
        target["hp"] -= (5 if inventory.get("sword", 0) > 0 else 2)
        if target["hp"] <= 0:
            mobs.remove(target)
            inventory["sticks"] += 1
            if target["type"] in ("zombie", "skeleton", "boss"):
                inventory["coal"] += (5 if target["type"] == "boss" else 1)
            if target["type"] in ("pig", "cow"):
                inventory["meat"] += 2
        return

def draw_mobs():
    colors = {
        "zombie": (45, 145, 65), "skeleton": (220, 220, 205),
        "sheep": (235, 235, 225), "pig": (235, 135, 155),
        "cow": (105, 75, 55), "wolf": (145, 145, 155), "tamed_wolf": (100, 175, 235), "boss": (100, 25, 35)
    }
    for mob in mobs:
        ground = ground_height(mob["x"], mob["z"])
        point = project((mob["x"], ground + 1.0, mob["z"]))
        if point is None:
            continue
        sx, sy, depth = point
        size = max(3, min(24, int(95 / depth)))
        color = colors.get(mob["type"], (180, 180, 180))
        pygame.draw.rect(screen, color, (sx - size // 2, sy - size, size, size * 2))
        pygame.draw.circle(screen, (25, 25, 25), (sx, sy - size // 2), max(1, size // 7))
        if mob["type"] in ("zombie", "skeleton", "boss"):
            pygame.draw.rect(screen, (70, 20, 20), (sx - size // 2, sy - size - 5, size, 3))
            pygame.draw.rect(screen, (220, 45, 45), (sx - size // 2, sy - size - 5,
                                                    int(size * mob["hp"] / max(1, mob.get("max_hp", 3))), 3))

def draw_health():
    bar_x, bar_y, bar_w, bar_h = 12, 42, 180, 18
    pygame.draw.rect(screen, (45, 35, 35), (bar_x, bar_y, bar_w, bar_h), border_radius=5)
    pygame.draw.rect(screen, (210, 45, 55),
                     (bar_x, bar_y, int(bar_w * player_health / 100), bar_h), border_radius=5)
    label = item_label_font.render("ЗДОРОВЬЕ " + str(player_health), True, (255, 255, 255))
    screen.blit(label, (bar_x + bar_w + 8, bar_y))

def draw_sky():
    # Полный цикл дня и ночи: 0..1.
    phase = (day_clock % 120.0) / 120.0
    daylight = max(0.12, (math.sin(phase * math.tau - math.pi / 2) + 1) / 2)
    sky = (int(18 + 97 * daylight), int(25 + 160 * daylight), int(55 + 190 * daylight))
    screen.fill(sky)
    if daylight < 0.42:
        darkness = pygame.Surface((W, H), pygame.SRCALPHA)
        darkness.fill((8, 12, 38, int((0.42 - daylight) * 105)))
        screen.blit(darkness, (0, 0))

def update_builder():
    now = pygame.time.get_ticks()

    if builder["step"] >= len(builder_plan):
        return

    bx, by, bz = builder_plan[builder["step"]]

    # Выбираем точку рядом с блоком, с внешней стороны дома
    dx = bx + 0.5 - (site_x + 2.5)
    dz = bz + 0.5 - (site_z + 2.5)
    length = math.sqrt(dx * dx + dz * dz)

    if length > 0:
        dx /= length
        dz /= length
    else:
        dz = -1

    target_x = bx + 0.5 + dx * 1.2
    target_z = bz + 0.5 + dz * 1.2

    # Идём к месту строительства
    mx = target_x - builder["x"]
    mz = target_z - builder["z"]
    distance = math.sqrt(mx * mx + mz * mz)

    if distance > 0.4:
        if now - builder["last_move"] >= 16:
            step = min(builder["speed"], distance)
            builder["x"] += mx / distance * step
            builder["z"] += mz / distance * step
            builder["last_move"] = now
        return

    # Строим только после прибытия
    if now - builder["last_build"] < builder["interval"]:
        return

    if (bx, by, bz) not in world:
        world[(bx, by, bz)] = "wood"

    builder["step"] += 1
    builder["last_build"] = now

def draw_builder():
    point = project((
        builder["x"],
        site_ground + 1.2,
        builder["z"]
    ))

    if point is None:
        return

    sx, sy, depth = point
    size = max(3, min(22, int(100 / depth)))

    pygame.draw.circle(
        screen, (30, 220, 70),
        (sx, sy - size), max(3, size // 3)
    )
    pygame.draw.rect(
        screen, (30, 150, 60),
        (sx - size // 3, sy - size, 2 * size // 3, size)
    )

# Сенсорные кнопки: расположение адаптируется под размер экрана
button_size = max(54, int(min(W, H) * 0.085))
buttons = {
    "jump": pygame.Rect(W - button_size - 22, H - button_size * 2.15, button_size, button_size),
    "sprint": pygame.Rect(W - button_size * 2.25, H - button_size * 1.15, button_size, button_size),
    "mine": pygame.Rect(W - button_size * 2.25, H - button_size * 2.25, button_size * 1.35, button_size * 0.82),
    "place": pygame.Rect(W - button_size * 1.05 - 12, H - button_size * 2.25, button_size * 1.35, button_size * 0.82),
    "craft": pygame.Rect(W - button_size * 2.25, H - button_size * 3.2, button_size * 2.55, button_size * 0.75),
    "attack": pygame.Rect(W - button_size * 3.75, H - button_size * 1.15, button_size * 1.35, button_size),
    "tame": pygame.Rect(W - button_size * 4.0, H - button_size * 2.25, button_size * 1.25, button_size * 0.82),
    "portal": pygame.Rect(W - button_size * 3.75, H - button_size * 3.2, button_size * 1.35, button_size * 0.75)
}

# Большой инвентарь: две страницы по 14 предметов.
inventory_items = ["dirt", "stone", "wood", "coal", "iron", "gold", "diamond",
                   "planks", "sticks", "glass", "brick", "table", "chair", "bed",
                   "sword", "armor", "shield", "door", "portal", "meat", "snow", "cactus"]
item_names = {
    "dirt":"Земля", "stone":"Камень", "wood":"Дерево", "coal":"Уголь",
    "iron":"Железо", "gold":"Золото", "diamond":"Алмаз", "planks":"Доски",
    "sticks":"Палки", "glass":"Стекло", "brick":"Кирпич", "table":"Стол",
    "chair":"Стул", "bed":"Кровать", "sword":"Меч", "armor":"Броня",
    "shield":"Щит", "door":"Дверь", "portal":"Портал", "meat":"Мясо",
    "snow":"Снег", "cactus":"Кактус"
}
item_label_font = pygame.font.Font(None, 18)
slot_w = max(54, int(W * 0.068))
inventory_rects = [pygame.Rect(10 + (i % 7) * (slot_w + 5), 82 + (i // 7) * 66, slot_w, 52) for i in range(14)]
page_rect = pygame.Rect(W - 120, 82, 105, 45)

labels = {
    "jump": "ПРЫЖОК",
    "sprint": "БЕГ",
    "mine": "КОПАТЬ",
    "place": "СТАВИТЬ",
    "craft": "КРАФТ",
    "attack": "УДАР", "tame": "ВОЛК", "portal": "ПОРТАЛ"
}

def draw_controls():
    visible_items = inventory_items[inventory_page * 14:(inventory_page + 1) * 14]
    for i, item in enumerate(visible_items):
        rect = inventory_rects[i]
        color = COLORS.get(item, (180, 180, 180))
        pygame.draw.rect(screen, (28, 35, 45), rect, border_radius=8)
        pygame.draw.rect(screen, color, rect.inflate(-10, -10), border_radius=5)
        pygame.draw.rect(screen, (255, 220, 55) if item == selected_block else (190, 200, 210),
                         rect, 3 if item == selected_block else 1, border_radius=8)
        count = item_label_font.render(str(inventory.get(item, 0)), True, (255,255,255))
        screen.blit(count, (rect.x + 4, rect.y + 2))
        label = item_label_font.render(item_names[item], True, (255,255,255))
        screen.blit(label, label.get_rect(center=(rect.centerx, rect.bottom + 10)))
    pygame.draw.rect(screen, (40, 65, 85), page_rect, border_radius=8)
    page_text = item_label_font.render("СУМКА " + str(inventory_page + 1) + "/2", True, (255,255,255))
    screen.blit(page_text, page_text.get_rect(center=page_rect.center))
    cx, cy = joystick_center
    pygame.draw.circle(screen, (30, 42, 54), (cx, cy), joystick_radius)
    pygame.draw.circle(screen, (205, 215, 225), (cx, cy), joystick_radius, 3)
    knob_x, knob_y = int(cx + joystick_vector[0] * joystick_radius), int(cy + joystick_vector[1] * joystick_radius)
    pygame.draw.circle(screen, (105, 135, 160), (knob_x, knob_y), int(joystick_radius * 0.43))
    pygame.draw.circle(screen, (235, 240, 245), (knob_x, knob_y), int(joystick_radius * 0.43), 2)
    for name, rect in buttons.items():
        pygame.draw.rect(screen, (75, 115, 145) if name in actions else (38, 52, 65), rect, border_radius=12)
        pygame.draw.rect(screen, (215, 225, 235), rect, 2, border_radius=12)
        text = item_label_font.render(labels[name], True, (255,255,255))
        screen.blit(text, text.get_rect(center=rect.center))


def ray_action(place=False):
    global world

    direction = (
        math.sin(yaw) * math.cos(pitch),
        math.sin(pitch),
        math.cos(yaw) * math.cos(pitch)
    )

    previous = None

    for step in range(1, 70):
        distance = step * 0.1

        pos = (
            math.floor(px + direction[0] * distance),
            math.floor(py + direction[1] * distance),
            math.floor(pz + direction[2] * distance)
        )

        if pos in world:
            if place and previous is not None:
                if selected_block in COLORS and inventory.get(selected_block, 0) > 0:
                    world[previous] = selected_block
                    inventory[selected_block] -= 1
            elif not place:
                block = world[pos]

                if block in inventory:
                    inventory[block] += 1
                elif block == "grass":
                    inventory["dirt"] += 1
                elif block == "leaves":
                    pass
                elif block == "sand":
                    inventory["dirt"] += 1

                del world[pos]
            return

        previous = pos


def craft_planks():
    # Кнопка крафта последовательно создаёт доступные предметы.
    recipes = [
        ("wood", 1, "planks", 4, "Созданы 4 доски"),
        ("stone", 2, "brick", 2, "Созданы 2 кирпича"),
        ("coal", 1, "glass", 1, "Создано стекло"),
        ("planks", 3, "table", 1, "Создан стол"),
        ("planks", 2, "chair", 1, "Создан стул"),
        ("planks", 3, "bed", 1, "Создана кровать"),
        ("iron", 2, "sword", 1, "Создан железный меч"),
        ("iron", 4, "armor", 1, "Создана броня"), ("iron", 2, "shield", 1, "Создан щит"),
        ("planks", 2, "door", 1, "Создана дверь"), ("diamond", 2, "portal", 1, "Создан блок портала")
    ]
    for source_item, needed, result_item, amount, message in recipes:
        if inventory.get(source_item, 0) >= needed:
            inventory[source_item] -= needed
            inventory[result_item] = inventory.get(result_item, 0) + amount
            print(message + "!", flush=True)
            return
    print("Не хватает ресурсов для крафта.", flush=True)

def handle_button(name):
    if name == "mine":
        ray_action()
    elif name == "place":
        ray_action(True)
    elif name == "craft":
        craft_planks()
    elif name == "attack":
        attack_mob()
    elif name == "tame":
        tame_wolf()
    elif name == "portal":
        use_portal()

def move_player():
    global px, py, pz, velocity_y

    keys = pygame.key.get_pressed()
    speed = 0.115
    if "sprint" in actions or keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
        speed *= 1.75

    # Аналоговый джойстик: X — в стороны, Y — вперёд/назад.
    move_x = joystick_vector[0]
    move_y = -joystick_vector[1]

    # Клавиатура и кнопки остаются доступными.
    if "forward" in actions or keys[pygame.K_w] or keys[pygame.K_UP]:
        move_y = max(move_y, 1.0)
    if "back" in actions or keys[pygame.K_s] or keys[pygame.K_DOWN]:
        move_y = min(move_y, -1.0)
    if "left" in actions or keys[pygame.K_a]:
        move_x = min(move_x, -1.0)
    if "right" in actions or keys[pygame.K_d]:
        move_x = max(move_x, 1.0)

    magnitude = math.sqrt(move_x * move_x + move_y * move_y)
    if magnitude > 1:
        move_x /= magnitude
        move_y /= magnitude

    dx = (math.sin(yaw) * move_y + math.cos(yaw) * move_x) * speed
    dz = (math.cos(yaw) * move_y - math.sin(yaw) * move_x) * speed

    nx, nz = px + dx, pz + dz
    if 0 < nx < 95:
        px = nx
    if 0 < nz < 95:
        pz = nz

    if ("jump" in actions or keys[pygame.K_SPACE]) and abs(velocity_y) < 0.001:
        if py <= ground_height(px, pz) + 1.61:
            velocity_y = 0.21

    velocity_y -= 0.012
    py += velocity_y

    floor = ground_height(px, pz) + 1.6
    if py < floor:
        py = floor
        velocity_y = 0


print("РАЗМЕР ЭКРАНА:", W, H, flush=True)
print("КНОПКИ:", buttons, flush=True)
def mouse_to_screen(pos):
    ww, wh = pygame.display.get_window_size()

    x = int(pos[0] * W / ww)
    y = int(pos[1] * H / wh)

    return (x, y)
def button_at(pos):
    for name, rect in buttons.items():
        if rect.collidepoint(pos):
            return name
    return None

def inventory_at(pos):
    global selected_block, inventory_page
    if page_rect.collidepoint(pos):
        inventory_page = 1 - inventory_page
        return True
    visible_items = inventory_items[inventory_page * 14:(inventory_page + 1) * 14]
    for i, rect in enumerate(inventory_rects):
        if rect.collidepoint(pos) and i < len(visible_items):
            selected_block = visible_items[i]
            return True
    return False

def update_actions_from_touches():
    actions.clear()
    for data in touches.values():
        if data.get("kind") == "button":
            name = data.get("button")
            if name in ("jump", "sprint"):
                actions.add(name)

def set_joystick(pos):
    global joystick_vector
    cx, cy = joystick_center
    dx = (pos[0] - cx) / float(joystick_radius)
    dy = (pos[1] - cy) / float(joystick_radius)
    length = math.sqrt(dx * dx + dy * dy)
    if length > 1:
        dx /= length
        dy /= length
    joystick_vector = [dx, dy]

running = True

while running:
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_LEFT:
                yaw -= 0.12
            elif event.key == pygame.K_RIGHT:
                yaw += 0.12
            elif event.key == pygame.K_SPACE:
                if abs(velocity_y) < 0.001:
                    velocity_y = 0.21

        elif event.type == pygame.MOUSEBUTTONDOWN:
            pos = mouse_to_screen(event.pos)
            if inventory_at(pos):
                continue

            name = button_at(pos)
            if name:
                if name in ("mine", "place", "craft", "attack", "tame", "portal"):
                    handle_button(name)
                else:
                    actions.add(name)
                    mouse_button = name
            elif math.dist(pos, joystick_center) <= joystick_radius * 1.6:
                set_joystick(pos)
                mouse_button = "joystick"
            else:
                dragging = True
                last_mouse = pos

        elif event.type == pygame.MOUSEBUTTONUP:
            if mouse_button:
                actions.discard(mouse_button)
            mouse_button = None
            joystick_vector = [0.0, 0.0]
            dragging = False
            last_mouse = None

        elif event.type == pygame.MOUSEMOTION:
            pos = mouse_to_screen(event.pos)
            if mouse_button == "joystick":
                set_joystick(pos)
            elif dragging:
                if last_mouse:
                    dx = pos[0] - last_mouse[0]
                    dy = pos[1] - last_mouse[1]
                    yaw += dx * 0.0045
                    pitch -= dy * 0.0045
                    pitch = max(-1.0, min(1.0, pitch))
                last_mouse = pos

        elif event.type == pygame.FINGERDOWN:
            pos = (int(event.x * W), int(event.y * H))

            if inventory_at(pos):
                touches[event.finger_id] = {"kind": "inventory", "pos": pos}
                continue

            name = button_at(pos)
            if name in ("mine", "place", "craft", "attack", "tame", "portal"):
                handle_button(name)
                touches[event.finger_id] = {"kind": "tap", "pos": pos}
            elif name in ("jump", "sprint"):
                touches[event.finger_id] = {"kind": "button", "button": name, "pos": pos}
                update_actions_from_touches()
            elif (joystick_finger is None and
                  math.dist(pos, joystick_center) <= joystick_radius * 1.7):
                joystick_finger = event.finger_id
                touches[event.finger_id] = {"kind": "joystick", "pos": pos}
                set_joystick(pos)
            else:
                touches[event.finger_id] = {"kind": "camera", "pos": pos}
                camera_touch = event.finger_id
                camera_last = pos

        elif event.type == pygame.FINGERMOTION:
            pos = (int(event.x * W), int(event.y * H))
            data = touches.get(event.finger_id)
            if data is None:
                continue
            data["pos"] = pos

            if data["kind"] == "joystick":
                set_joystick(pos)
            elif data["kind"] == "camera" and event.finger_id == camera_touch:
                if camera_last is not None:
                    dx = pos[0] - camera_last[0]
                    dy = pos[1] - camera_last[1]
                    yaw += dx * 0.0045
                    pitch -= dy * 0.0045
                    pitch = max(-1.0, min(1.0, pitch))
                camera_last = pos

        elif event.type == pygame.FINGERUP:
            data = touches.pop(event.finger_id, None)
            if data and data.get("kind") == "joystick":
                joystick_finger = None
                joystick_vector = [0.0, 0.0]
            if event.finger_id == camera_touch:
                camera_touch = None
                camera_last = None
            update_actions_from_touches()

    dt = min(clock.tick(40) / 1000.0, 0.05)
    day_clock += dt
    update_weather(dt)
    move_player()
    update_builder()
    update_mobs(dt)
    draw_sky()
    draw_weather()

    draw_world()
    draw_mobs()
    draw_builder()

    draw_controls()
    draw_health()
    phase_name = "ДЕНЬ" if math.sin((day_clock % 120.0) / 120.0 * math.tau - math.pi / 2) > -0.15 else "НОЧЬ"
    time_label = item_label_font.render(phase_name, True, (255, 245, 170))
    screen.blit(time_label, (W - 90, 12))
    weather_label = item_label_font.render("ПОГОДА: " + {"clear":"ЯСНО","rain":"ДОЖДЬ","snow":"СНЕГ","storm":"ГРОЗА"}.get(weather, "ЯСНО"), True, (255,255,255))
    screen.blit(weather_label, (W - 160, 54))
    biome_name = "ПУСТЫНЯ" if px >= 70 else ("СНЕЖНЫЕ ГОРЫ" if pz >= 72 else ("ЛЕС" if px < 34 else "РАВНИНЫ"))
    biome_label = item_label_font.render("БИОМ: " + biome_name, True, (255,255,255))
    screen.blit(biome_label, (W - 180, 76))

    info = font.render("MINICRAFT 3D | BIG WORLD | FPS: " +
                       str(int(clock.get_fps())), True, (255,255,255))
    screen.blit(info, (10, 10))

    pygame.display.flip()
    if pygame.time.get_ticks() - last_save_time > 30000:
        save_game()
        last_save_time = pygame.time.get_ticks()

save_game()
pygame.quit()
