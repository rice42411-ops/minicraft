import pygame
import math
import random
import json
import os
import copy

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
W, H = screen.get_size()
pygame.display.set_caption("MiniCraft 3D")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 22)
small = pygame.font.Font(None, 18)

COLORS = {
    "grass": (75, 175, 65), "dirt": (125, 80, 45), "stone": (125, 130, 135),
    "wood": (110, 70, 35), "planks": (180, 135, 75), "leaves": (35, 125, 45),
    "sand": (225, 205, 130), "water": (45, 110, 220), "coal": (35, 35, 35),
    "iron": (190, 150, 120), "diamond": (40, 230, 220), "glass": (150, 220, 235),
    "brick": (165, 75, 55), "table": (145, 95, 50), "chair": (175, 120, 65),
    "bed": (190, 70, 90), "gold": (235, 190, 35), "snow": (235, 245, 255),
    "door": (125, 75, 35), "portal": (135, 55, 210), "cactus": (45, 145, 75)
}
PASSABLE = {"water", "door"}

inventory_items = ["dirt", "stone", "wood", "coal", "iron", "gold", "diamond",
                   "planks", "sticks", "glass", "brick", "table", "chair", "bed",
                   "sword", "armor", "shield", "door", "portal", "meat", "snow", "cactus"]
item_names = dict(zip(inventory_items, [
    "Земля", "Камень", "Дерево", "Уголь", "Железо", "Золото", "Алмаз", "Доски",
    "Палки", "Стекло", "Кирпич", "Стол", "Стул", "Кровать", "Меч", "Броня",
    "Щит", "Дверь", "Портал", "Мясо", "Снег", "Кактус"]))
inventory = {item: 0 for item in inventory_items}
inventory["sword"] = 1
selected_block = "dirt"

# Что создаём: (из чего, сколько нужно, сколько получится)
RECIPES = {
    "planks": ("wood", 1, 4), "sticks": ("planks", 2, 4), "brick": ("stone", 2, 2),
    "glass": ("coal", 1, 1), "table": ("planks", 3, 1), "chair": ("planks", 2, 1),
    "bed": ("planks", 3, 1), "sword": ("iron", 2, 1), "armor": ("iron", 4, 1),
    "shield": ("iron", 2, 1), "door": ("planks", 2, 1), "portal": ("diamond", 2, 1)
}

# ---------- Мир ----------
world = {}
random.seed(12)

def top_y(x, z):
    for y in range(32, -1, -1):
        if (x, y, z) in world:
            return y
    return -1

for x in range(96):
    for z in range(96):
        height = max(1, 4 + int(2 * math.sin(x * 0.22) + 2 * math.cos(z * 0.19) +
                                math.sin((x + z) * 0.15)))
        for y in range(height):
            world[(x, y, z)] = "grass" if y == height - 1 else ("stone" if y < 2 else "dirt")

# Пещеры и руды
for x in range(2, 94):
    for z in range(2, 94):
        for y in range(1, 3):
            pos = (x, y, z)
            if world.get(pos) != "stone":
                continue
            if math.sin(x * 0.7 + z * 0.4 + y) + math.cos(z * 0.8 - x * 0.3) > 1.25:
                del world[pos]
                continue
            r = random.random()
            if y == 1 and r < 0.035:
                world[pos] = "diamond"
            elif r < 0.13:
                world[pos] = "iron"
            elif r < 0.28:
                world[pos] = "coal"
            elif r < 0.31:
                world[pos] = "gold"

# Пустыня и снег
for (x, y, z), block in list(world.items()):
    if block == "grass":
        if x >= 70:
            world[(x, y, z)] = "sand"
        elif z >= 72:
            world[(x, y, z)] = "snow"

# Озеро: заменяем верхний блок, без пустоты под водой
for x in range(13, 20):
    for z in range(13, 20):
        if (x - 16) ** 2 + (z - 16) ** 2 <= 9:
            world[(x, top_y(x, z), z)] = "water"

# Деревья
trees = [(3, 4), (10, 5), (6, 12)]
trees += [(random.randint(4, 66), random.randint(4, 94)) for _ in range(110)]
for tx, tz in trees:
    ground = top_y(tx, tz) + 1
    if world.get((tx, ground - 1, tz)) != "grass":
        continue
    for y in range(ground, ground + 3):
        world[(tx, y, tz)] = "wood"
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            for dy in range(2):
                world.setdefault((tx + dx, ground + 2 + dy, tz + dz), "leaves")

# ---------- Состояние ----------
px, py, pz = 8.0, 6.0, -4.0
yaw = pitch = velocity_y = 0.0
player_health = 100
day_clock = 0.0
SAVE_FILE = "minicraft_save.json"
last_save_time = 0
weather = "clear"
weather_timer = 0.0
tamed_wolves = 0
inventory_page = 0
portal_world = 0
message, message_until = "Выбери предмет и нажми КРАФТ", 5000

def notify(text):
    global message, message_until
    message, message_until = text, pygame.time.get_ticks() + 2500
    print(text, flush=True)

def solid(x, y, z):
    block = world.get((x, y, z))
    return block is not None and block not in PASSABLE

def ground_height(x, z, from_y=32):
    """Первая опора под высотой from_y."""
    bx, bz = math.floor(x), math.floor(z)
    for y in range(math.floor(from_y), -1, -1):
        if solid(bx, y, bz):
            return y + 1
    return 0

def body_cells(x, feet, z):
    r = 0.25
    for bx in range(math.floor(x - r), math.floor(x + r) + 1):
        for by in range(math.floor(feet + 0.01), math.floor(feet + 1.75) + 1):
            for bz in range(math.floor(z - r), math.floor(z + r) + 1):
                yield bx, by, bz

def is_free(x, feet, z):
    return not any(solid(*cell) for cell in body_cells(x, feet, z))

# ---------- Строитель ----------
site_x, site_z = 22, 22
site_ground = max(top_y(site_x + dx, site_z + dz) + 1 for dx in range(5) for dz in range(5))
builder_plan = []
for dx in range(5):
    for dz in range(5):
        if dx in (0, 4) or dz in (0, 4):
            for dy in range(2):
                if not (dz == 0 and dx == 2):
                    builder_plan.append((site_x + dx, site_ground + dy, site_z + dz))
builder_plan += [(site_x + dx, site_ground + 2, site_z + dz)
                 for dx in range(5) for dz in range(5)]
builder = {"step": 0, "last_build": 0, "interval": 800,
           "x": float(site_x - 3), "z": float(site_z - 3), "speed": 0.07}

# ---------- Мобы ----------
mobs = []
for mob_type, amount in (("zombie", 9), ("skeleton", 5), ("sheep", 8),
                         ("pig", 6), ("cow", 5), ("wolf", 5)):
    for _ in range(amount):
        mobs.append({"type": mob_type, "x": float(random.randint(5, 90)),
                     "z": float(random.randint(5, 90)),
                     "hp": 3 if mob_type in ("zombie", "skeleton") else 2,
                     "cooldown": 0, "wander": random.random() * math.tau})
mobs.append({"type": "boss", "x": 48.0, "z": 48.0, "hp": 35, "max_hp": 35,
             "cooldown": 0, "wander": 0.0})

hunger = 100.0
render_radius = 12
screen_mode = "menu"
step_timer = 0.0

def make_sound(freq, length, noise=0.0):
    info = pygame.mixer.get_init()
    if not info:
        return None
    rate, channels = info[0], info[2]
    rng = random.Random(freq)  # свой генератор, чтобы не менять мир
    data = bytearray()
    for i in range(int(rate * length)):
        fade = 1 - i / (rate * length)
        wave = math.sin(math.tau * freq * i / rate) * (1 - noise) + rng.uniform(-1, 1) * noise
        data += int(wave * fade * 7000).to_bytes(2, "little", signed=True) * channels
    return pygame.mixer.Sound(buffer=bytes(data))

try:
    sounds = {"dig": make_sound(120, 0.12, 0.7), "place": make_sound(220, 0.08, 0.2),
              "hit": make_sound(90, 0.15, 0.4), "step": make_sound(70, 0.05, 0.9),
              "eat": make_sound(330, 0.15, 0.5), "craft": make_sound(660, 0.15)}
except Exception as error:
    print("Без звука:", error, flush=True)
    sounds = {}

def play(name):
    if sounds.get(name):
        sounds[name].play()

# ---------- Сохранение ----------
def save_game():
    try:
        data = {
            "world": [[x, y, z, b] for (x, y, z), b in world.items()],
            "inventory": inventory, "player": [px, py, pz, yaw, pitch],
            "health": player_health, "day_clock": day_clock, "mobs": mobs,
            "weather": weather, "tamed_wolves": tamed_wolves,
            "builder_step": builder["step"],
            "hunger": hunger, "render_radius": render_radius
        }
        with open(SAVE_FILE + ".tmp", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(SAVE_FILE + ".tmp", SAVE_FILE)
    except Exception as error:
        print("Не удалось сохранить мир:", error, flush=True)

def load_game():
    global world, px, py, pz, yaw, pitch, player_health, day_clock, mobs, weather, tamed_wolves, hunger, render_radius
    if not os.path.exists(SAVE_FILE):
        return
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        saved = {(int(x), int(y), int(z)): b
                 for x, y, z, b in data.get("world", []) if b in COLORS}
        if saved:
            world = saved
        for item, amount in data.get("inventory", {}).items():
            if item in inventory:
                inventory[item] = max(0, int(amount))
        player = [float(v) for v in data.get("player", [])]
        if len(player) == 5 and all(map(math.isfinite, player)):
            px, py, pz, yaw, pitch = player
        player_health = max(1, min(100, int(data.get("health", 100))))
        day_clock = max(0.0, float(data.get("day_clock", 0)))
        known = {"zombie", "skeleton", "sheep", "pig", "cow", "wolf", "tamed_wolf", "boss"}
        if isinstance(data.get("mobs"), list):
            mobs = [m for m in data["mobs"] if isinstance(m, dict)
                    and m.get("type") in known and {"x", "z", "hp"} <= m.keys()]
        if data.get("weather") in ("clear", "rain", "snow", "storm"):
            weather = data["weather"]
        tamed_wolves = max(0, int(data.get("tamed_wolves", 0)))
        # В старых сохранениях прогресса строителя нет: восстанавливаем по дому
        built = [i + 1 for i, p in enumerate(builder_plan) if world.get(p) == "wood"]
        builder["step"] = int(data.get("builder_step", max(built, default=0)))
        hunger = max(0.0, min(100.0, float(data.get("hunger", 100))))
        render_radius = data.get("render_radius", 12)
        notify("Мир загружен!")
    except Exception as error:
        print("Не удалось загрузить сохранение:", error, flush=True)
        os.replace(SAVE_FILE, SAVE_FILE + ".bak")  # не затираем повреждённый файл

# Снимок чистого мира для кнопки «Новый мир»
fresh = copy.deepcopy((world, inventory, mobs))

def new_world():
    global world, mobs, px, pz, py, yaw, pitch, velocity_y, player_health
    global hunger, day_clock, weather, tamed_wolves
    if os.path.exists(SAVE_FILE):
        os.replace(SAVE_FILE, SAVE_FILE + ".old")  # копия прошлого мира
    world, items, mobs = copy.deepcopy(fresh)
    # Геометрия старого мира больше не подходит новому миру.
    chunk_meshes.clear()
    dirty_chunks.clear()
    inventory.update(items)
    builder.update(step=0, last_build=0, x=float(site_x - 3), z=float(site_z - 3))
    px = pz = 8.0
    py = ground_height(px, pz) + 1.6
    yaw = pitch = velocity_y = day_clock = 0.0
    player_health, hunger, tamed_wolves, weather = 100, 100.0, 0, "clear"
    save_game()

load_game()
px = max(1.0, min(94.0, px))
pz = max(1.0, min(94.0, pz))
if not is_free(px, py - 1.6, pz):
    py = ground_height(px, pz) + 1.6

def respawn():
    global px, py, pz, velocity_y, player_health, hunger
    player_health, velocity_y, hunger = 100, 0.0, 100.0
    px, pz = 8.0, 8.0
    py = ground_height(px, pz) + 1.6
    notify("Вы возродились!")

# ---------- Отрисовка мира ----------
FOV = 500
FACES = [
    ((0, 0, -1), [(0,0,0),(1,0,0),(1,1,0),(0,1,0)]),
    ((0, 0, 1), [(0,0,1),(0,1,1),(1,1,1),(1,0,1)]),
    ((-1, 0, 0), [(0,0,0),(0,1,0),(0,1,1),(0,0,1)]),
    ((1, 0, 0), [(1,0,0),(1,0,1),(1,1,1),(1,1,0)]),
    ((0, 1, 0), [(0,1,0),(1,1,0),(1,1,1),(0,1,1)]),
    ((0, -1, 0), [(0,0,0),(0,0,1),(1,0,1),(1,0,0)])
]

def project(point):
    dx, dy, dz = point[0] - px, point[1] - py, point[2] - pz
    sy, cy = math.sin(yaw), math.cos(yaw)
    sp, cp = math.sin(pitch), math.cos(pitch)
    horizontal = dx * sy + dz * cy
    depth = horizontal * cp + dy * sp
    if depth <= 0.15:
        return None
    side = dx * cy - dz * sy
    vertical = dy * cp - horizontal * sp
    return int(W / 2 + side * FOV / depth), int(H / 2 - vertical * FOV / depth), depth

# Геометрия хранится по чанкам. Пересчитываются только чанки, в которых
# изменился блок (и соседние чанки, если изменение было на границе).
CHUNK_SIZE = 16
chunk_meshes = {}
dirty_chunks = set()

def chunk_key(x, z):
    return x // CHUNK_SIZE, z // CHUNK_SIZE

def mark_chunk_dirty(x, z):
    cx, cz = chunk_key(x, z)
    dirty_chunks.add((cx, cz))
    lx, lz = x % CHUNK_SIZE, z % CHUNK_SIZE
    if lx == 0: dirty_chunks.add((cx - 1, cz))
    if lx == CHUNK_SIZE - 1: dirty_chunks.add((cx + 1, cz))
    if lz == 0: dirty_chunks.add((cx, cz - 1))
    if lz == CHUNK_SIZE - 1: dirty_chunks.add((cx, cz + 1))

def set_block(pos, block):
    if world.get(pos) != block:
        world[pos] = block
        mark_chunk_dirty(pos[0], pos[2])

def remove_block(pos):
    if pos in world:
        del world[pos]
        mark_chunk_dirty(pos[0], pos[2])

def rebuild_chunk(cx, cz):
    faces = []
    x0, z0 = cx * CHUNK_SIZE, cz * CHUNK_SIZE
    for bx in range(max(0, x0), min(96, x0 + CHUNK_SIZE)):
        for bz in range(max(0, z0), min(96, z0 + CHUNK_SIZE)):
            for by in range(32):
                block = world.get((bx, by, bz))
                if block is None:
                    continue
                base_color = COLORS.get(block)
                if base_color is None:
                    continue
                for (nx, ny, nz), vertices in FACES:
                    if (bx + nx, by + ny, bz + nz) in world:
                        continue
                    shade = 0.72 + ny * 0.22
                    color = tuple(min(255, int(c * shade)) for c in base_color)
                    world_vertices = tuple((bx + vx, by + vy, bz + vz) for vx, vy, vz in vertices)
                    faces.append((world_vertices, color, (nx, ny, nz), bx + 0.5, by + 0.5, bz + 0.5))
    chunk_meshes[(cx, cz)] = faces
    dirty_chunks.discard((cx, cz))

def draw_world():
    cx, cz, radius = math.floor(px), math.floor(pz), render_radius
    min_cx = max(0, (cx - radius) // CHUNK_SIZE)
    max_cx = min(5, (cx + radius) // CHUNK_SIZE)
    min_cz = max(0, (cz - radius) // CHUNK_SIZE)
    max_cz = min(5, (cz + radius) // CHUNK_SIZE)
    fx, fz = math.sin(yaw), math.cos(yaw)
    faces = []
    for ccx in range(min_cx, max_cx + 1):
        for ccz in range(min_cz, max_cz + 1):
            center_x = ccx * CHUNK_SIZE + CHUNK_SIZE * 0.5
            center_z = ccz * CHUNK_SIZE + CHUNK_SIZE * 0.5
            rx, rz = center_x - px, center_z - pz
            if rx * rx + rz * rz > (radius + 12) ** 2:
                continue
            ahead = rx * fx + rz * fz
            if abs(pitch) < 0.6 and ahead < -CHUNK_SIZE:
                continue
            key = (ccx, ccz)
            if key in dirty_chunks or key not in chunk_meshes:
                rebuild_chunk(ccx, ccz)
            for vertices, color, normal, bx, by, bz in chunk_meshes[key]:
                if by < math.floor(py) - 12 or by > math.floor(py) + 14:
                    continue
                rx, rz = bx - px, bz - pz
                if rx * rx + rz * rz > radius * radius:
                    continue
                nx, ny, nz = normal
                if (nx * (px - bx - nx * 0.5) + ny * (py - by - ny * 0.5)
                        + nz * (pz - bz - nz * 0.5)) <= 0:
                    continue
                pts = [project(v) for v in vertices]
                if any(p is None for p in pts):
                    continue
                faces.append((sum(v[2] for v in pts) * 0.25,
                              [v[:2] for v in pts], color))
    faces.sort(key=lambda face: face[0], reverse=True)
    for _, points, color in faces:
        pygame.draw.polygon(screen, color, points)
        pygame.draw.polygon(screen, (35, 35, 35), points, 1)

# ---------- Обновление ----------
def move_mob(mob, dx, dz):
    nx = max(1, min(94, mob["x"] + dx))
    nz = max(1, min(94, mob["z"] + dz))
    here = mob.get("y", ground_height(mob["x"], mob["z"]))
    there = ground_height(nx, nz, here + 0.5)
    if not solid(math.floor(nx), math.floor(there + 0.5), math.floor(nz)):
        mob["x"], mob["z"], mob["y"] = nx, nz, there

def update_mobs(dt):
    global player_health
    f = dt * 60
    for mob in mobs:
        mob["cooldown"] = max(0, mob.get("cooldown", 0) - dt)
        mob.setdefault("y", ground_height(mob["x"], mob["z"]))
        dx, dz = px - mob["x"], pz - mob["z"]
        distance = math.hypot(dx, dz)
        kind = mob["type"]
        hostile = kind in ("zombie", "skeleton", "boss")
        if hostile and 0.1 < distance < (18 if kind == "boss" else 11):
            speed = {"boss": 0.010, "zombie": 0.018, "skeleton": 0.012}[kind]
            move_mob(mob, dx / distance * speed * f, dz / distance * speed * f)
        elif kind == "tamed_wolf":
            if distance > 2.0:
                move_mob(mob, dx / distance * 0.035 * f, dz / distance * 0.035 * f)
        elif not hostile:
            mob["wander"] = mob.get("wander", 0) + dt * 0.35
            move_mob(mob, math.cos(mob["wander"]) * 0.004 * f, math.sin(mob["wander"]) * 0.004 * f)
        near = distance < 1.5 and abs(py - 1.6 - mob["y"]) < 2
        if hostile and near and mob["cooldown"] <= 0:
            cut = min(0.65, inventory["armor"] * 0.12 + inventory["shield"] * 0.18)
            damage = {"boss": 18, "zombie": 8, "skeleton": 5}[kind]
            player_health = max(0, player_health - max(1, int(damage * (1 - cut))))
            mob["cooldown"] = 1.3 if kind == "boss" else 1.1
            if player_health == 0:
                respawn()

def update_weather(dt):
    global weather, weather_timer
    weather_timer += dt
    if weather_timer > 38:
        weather_timer = 0
        weather = random.choice(("clear", "rain", "snow", "storm"))

def update_builder(f):
    if builder["step"] >= len(builder_plan):
        return
    bx, by, bz = builder_plan[builder["step"]]
    dx, dz = bx - site_x - 2, bz - site_z - 2
    length = math.hypot(dx, dz)
    dx, dz = (dx / length, dz / length) if length else (0, -1)
    mx = bx + 0.5 + dx * 1.2 - builder["x"]
    mz = bz + 0.5 + dz * 1.2 - builder["z"]
    distance = math.hypot(mx, mz)
    if distance > 0.4:
        step = min(builder["speed"] * f, distance)
        builder["x"] += mx / distance * step
        builder["z"] += mz / distance * step
        return
    now = pygame.time.get_ticks()
    if now - builder["last_build"] < builder["interval"]:
        return
    if (bx, by, bz) in body_cells(px, py - 1.6, pz):
        return  # ждём, пока игрок отойдёт
    if (bx, by, bz) not in world:
        set_block((bx, by, bz), "wood")
    builder["step"] += 1
    builder["last_build"] = now

# ---------- Действия ----------
def tame_wolf():
    global tamed_wolves
    near = [m for m in mobs if m["type"] == "wolf" and math.hypot(m["x"] - px, m["z"] - pz) < 3]
    if near and inventory["meat"] > 0:
        inventory["meat"] -= 1
        near[0]["type"] = "tamed_wolf"
        tamed_wolves += 1
        notify("Волк приручён!")
    else:
        notify("Нужны мясо и волк рядом")

def use_portal():
    global px, py, pz, portal_world, velocity_y
    for (bx, by, bz), block in world.items():
        if block == "portal" and math.hypot(bx + 0.5 - px, bz + 0.5 - pz) < 2.2:
            portal_world = (portal_world + 1) % 3
            px, pz = ((8.0, 8.0), (12.0, 12.0), (82.0, 82.0))[portal_world]
            py, velocity_y = ground_height(px, pz) + 1.6, 0.0
            notify("Переход в другой мир!")
            return
    notify("Поставь портал и подойди к нему")

def attack_mob():
    targets = [(math.hypot(m["x"] - px, m["z"] - pz), i) for i, m in enumerate(mobs)
               if m["type"] != "tamed_wolf"]
    if not targets or min(targets)[0] >= 2.8:
        return
    target = mobs[min(targets)[1]]
    play("hit")
    target["hp"] -= 5 if inventory["sword"] > 0 else 2
    if target["hp"] <= 0:
        mobs.remove(target)
        inventory["sticks"] += 1
        if target["type"] in ("zombie", "skeleton", "boss"):
            inventory["coal"] += 5 if target["type"] == "boss" else 1
        if target["type"] in ("pig", "cow", "sheep"):
            inventory["meat"] += 2

def ray_action(place=False):
    direction = (math.sin(yaw) * math.cos(pitch), math.sin(pitch),
                 math.cos(yaw) * math.cos(pitch))
    previous = None
    for step in range(1, 70):
        pos = tuple(math.floor(o + d * step * 0.1) for o, d in zip((px, py, pz), direction))
        if pos not in world:
            previous = pos
            continue
        if not place:
            block = world[pos]
            if pos[1] == 0:
                notify("Нижний слой нельзя сломать")
                return
            item = "dirt" if block in ("grass", "sand") else block
            if item in inventory:
                inventory[item] += 1
            remove_block(pos)
            play("dig")
        elif previous and selected_block in COLORS and inventory[selected_block] > 0:
            x, y, z = previous
            if (0 <= x < 96 and 0 <= y < 32 and 0 <= z < 96
                    and previous not in body_cells(px, py - 1.6, pz)):
                set_block(previous, selected_block)
                inventory[selected_block] -= 1
                play("place")
        return

def craft():
    if selected_block not in RECIPES:
        notify("Для этого предмета нет рецепта")
        return
    source, needed, amount = RECIPES[selected_block]
    if inventory[source] < needed:
        notify(f"Нужно: {item_names[source]} x{needed}")
        return
    inventory[source] -= needed
    inventory[selected_block] += amount
    play("craft")
    notify(f"Создано: {item_names[selected_block]} x{amount}")

# ---------- Управление ----------
actions = set()
touches = {}
joystick_center = (int(W * 0.13), int(H * 0.78))
joystick_radius = max(48, int(min(W, H) * 0.085))
joystick_vector = [0.0, 0.0]
mouse_button = None
last_mouse = None

size = max(54, int(min(W, H) * 0.085))
bw, bh, gap = int(size * 1.25), int(size * 0.85), 8

def cell(col, row, span=1):
    return pygame.Rect(W - 12 - (3 - col) * (bw + gap), H - 12 - (row + 1) * (bh + gap),
                       bw * span + gap * (span - 1), bh)

buttons = {"attack": cell(0, 0), "sprint": cell(1, 0), "jump": cell(2, 0),
           "tame": cell(0, 1), "mine": cell(1, 1), "place": cell(2, 1),
           "portal": cell(0, 2), "craft": cell(1, 2, 2), "view": cell(2, 3), "eat": cell(1, 3), "range": cell(0, 3)}
labels = {"jump": "ПРЫЖОК", "sprint": "БЕГ", "mine": "КОПАТЬ", "place": "СТАВИТЬ",
          "craft": "КРАФТ", "attack": "УДАР", "tame": "ВОЛК", "portal": "ПОРТАЛ", "view": "ВИД", "eat": "ЕСТЬ", "range": "ДАЛЬНОСТЬ"}
taps = {"mine": ray_action, "place": lambda: ray_action(True), "craft": lambda: open_screen("craft"),
        "attack": attack_mob, "tame": tame_wolf, "portal": use_portal,
        "view": toggle_view, "eat": eat, "range": change_range}

slot_w = max(54, int(W * 0.068))
inventory_rects = [pygame.Rect(10 + (i % 7) * (slot_w + 5), 82 + (i // 7) * 66, slot_w, 52)
                   for i in range(14)]
pages = math.ceil(len(inventory_items) / 14)
page_rect = pygame.Rect(W - 120, 100, 105, 45)

def inventory_at(pos):
    global selected_block, inventory_page
    if page_rect.collidepoint(pos):
        inventory_page = (inventory_page + 1) % pages
        return True
    for rect, item in zip(inventory_rects, inventory_items[inventory_page * 14:]):
        if rect.collidepoint(pos):
            selected_block = item
            return True
    return False

def set_joystick(pos):
    dx = (pos[0] - joystick_center[0]) / joystick_radius
    dy = (pos[1] - joystick_center[1]) / joystick_radius
    length = max(1.0, math.hypot(dx, dy))
    joystick_vector[:] = dx / length, dy / length

def look(old, new):
    global yaw, pitch
    yaw += (new[0] - old[0]) * 0.0045
    pitch = max(-1.0, min(1.0, pitch - (new[1] - old[1]) * 0.0045))

def press(pos):
    """Возвращает тип нажатия: кнопка, джойстик или камера."""
    if screen_mode != "game":
        overlay_press(pos)
        return "ui"
    if menu_button.collidepoint(pos):
        open_screen("menu")
        return "ui"
    if inventory_at(pos):
        return "ui"
    for name, rect in buttons.items():
        if rect.collidepoint(pos):
            if name in taps:
                taps[name]()
                return "ui"
            actions.add(name)
            return name
    if math.dist(pos, joystick_center) <= joystick_radius * 1.6:
        set_joystick(pos)
        return "joystick"
    return "camera"

def release(kind):
    if kind == "joystick":
        joystick_vector[:] = 0.0, 0.0
    actions.discard(kind)

def mouse_to_screen(pos):
    ww, wh = pygame.display.get_window_size()
    return int(pos[0] * W / ww), int(pos[1] * H / wh)

def move_player(f):
    global px, py, pz, velocity_y
    keys = pygame.key.get_pressed()
    speed = 0.115 * f
    if "sprint" in actions or keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
        speed *= 1.75
    move_x, move_y = joystick_vector[0], -joystick_vector[1]
    if keys[pygame.K_w] or keys[pygame.K_UP]:
        move_y = 1.0
    if keys[pygame.K_s] or keys[pygame.K_DOWN]:
        move_y = -1.0
    if keys[pygame.K_a]:
        move_x = -1.0
    if keys[pygame.K_d]:
        move_x = 1.0
    length = max(1.0, math.hypot(move_x, move_y))
    move_x, move_y = move_x / length, move_y / length

    dx = (math.sin(yaw) * move_y + math.cos(yaw) * move_x) * speed
    dz = (math.cos(yaw) * move_y - math.sin(yaw) * move_x) * speed
    feet = py - 1.6
    grounded = velocity_y <= 0 and not is_free(px, feet - 0.05, pz)

    for step_x, step_z in ((dx, 0), (0, dz)):
        nx = max(1.0, min(94.0, px + step_x))
        nz = max(1.0, min(94.0, pz + step_z))
        if is_free(nx, feet, nz):
            px, pz = nx, nz
        elif grounded:  # подъём на ступеньку в один блок
            up = math.floor(feet + 0.01) + 1
            if is_free(nx, up, nz) and is_free(px, up, pz):
                px, pz, feet = nx, nz, up

    if grounded and ("jump" in actions or keys[pygame.K_SPACE]):
        velocity_y = 0.21
    velocity_y = max(-0.4, velocity_y - 0.012 * f)
    new_feet = feet + velocity_y * f
    if is_free(px, new_feet, pz):
        feet = new_feet
    else:
        if velocity_y < 0:
            feet = math.floor(feet + 0.01)
        velocity_y = 0.0
    global step_timer
    if grounded and math.hypot(move_x, move_y) > 0.1:
        step_timer += f
        if step_timer > 14:
            step_timer = 0
            play("step")
    py = feet + 1.6
    if feet < -10:
        respawn()

# ---------- Персонаж и камера ----------
third_person = True

def toggle_view():
    global third_person
    third_person = not third_person

def camera_position():
    """Точка позади и выше игрока; не проходит сквозь блоки."""
    dx = -math.sin(yaw) * math.cos(pitch) * 4
    dy = -math.sin(pitch) * 4 + 1.0
    dz = -math.cos(yaw) * math.cos(pitch) * 4
    best = (px, py, pz)
    for i in range(1, 21):
        point = (px + dx * i / 20, py + dy * i / 20, pz + dz * i / 20)
        if solid(*(math.floor(v) for v in point)):
            break
        best = point
    return best

def aim_point():
    d = (math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch))
    for step in range(1, 70):
        point = tuple(o + v * step * 0.1 for o, v in zip((px, py, pz), d))
        if tuple(math.floor(c) for c in point) in world:
            break
    return point

def draw_figure(x, feet, z, walking, skin, shirt, legs, scale=1.0, animal=False):
    point = project((x, feet + 0.9 * scale, z))
    if point is None or point[2] < 1.0:
        return None
    sx, sy, depth = point
    u = FOV / depth * scale
    swing = math.sin(pygame.time.get_ticks() * 0.012) * 0.12 if walking else 0

    def box(left, top, width, height, color):
        rect = (int(sx + left * u), int(sy + top * u), int(width * u) + 1, int(height * u) + 1)
        pygame.draw.rect(screen, color, rect)
        pygame.draw.rect(screen, (25, 25, 25), rect, 1)

    if animal:
        for i, left in enumerate((-0.45, -0.25, 0.15, 0.35)):
            box(left, 0.5, 0.12, 0.4 + (swing if i % 2 else -swing), legs)
        box(-0.5, 0.05, 1.0, 0.5, shirt)
        box(0.3, -0.25, 0.4, 0.4, skin)
        box(0.52, -0.15, 0.08, 0.08, (20, 20, 20))
    else:
        box(-0.23, 0.2, 0.21, 0.7 + swing, legs)
        box(0.02, 0.2, 0.21, 0.7 - swing, legs)
        box(-0.43, -0.45, 0.18, 0.65 - swing, skin)
        box(0.25, -0.45, 0.18, 0.65 + swing, skin)
        box(-0.25, -0.45, 0.5, 0.65, shirt)
        box(-0.25, -0.95, 0.5, 0.5, skin)
    return sx, int(sy - 1.1 * u), int(u)

def draw_player(x, y, z, walking):
    top = draw_figure(x, y - 1.6, z, walking, (220, 170, 130), (30, 150, 170), (45, 60, 140))
    if top:  # волосы
        sx, sy, u = top
        pygame.draw.rect(screen, (80, 50, 30), (sx - u // 4, sy + int(u * 0.15), u // 2, u // 3))

def is_night():
    return math.sin((day_clock % 120.0) / 120.0 * math.tau - math.pi / 2) <= -0.15

spawn_timer = 0.0

def update_survival(dt):
    global hunger, player_health, spawn_timer
    hunger = max(0.0, hunger - dt * 0.3)
    spawn_timer += dt
    if spawn_timer < 3:
        return
    spawn_timer = 0.0
    if hunger == 0:
        player_health = max(0, player_health - 4)
        if player_health == 0:
            respawn()
    elif hunger > 60:
        player_health = min(100, player_health + 2)
    enemies = [m for m in mobs if m["type"] in ("zombie", "skeleton")]
    if not is_night():
        for m in enemies:
            mobs.remove(m)
    elif len(enemies) < 10:
        angle = random.random() * math.tau
        x, z = px + math.cos(angle) * 12, pz + math.sin(angle) * 12
        if 1 <= x <= 94 and 1 <= z <= 94:
            mobs.append({"type": random.choice(("zombie", "skeleton")), "x": x, "z": z,
                         "hp": 3, "cooldown": 1, "wander": 0.0})

def eat():
    global hunger
    if inventory["meat"] < 1:
        notify("Нет мяса: поохоться на свинью, корову или овцу")
    elif hunger > 95:
        notify("Ты сыт")
    else:
        inventory["meat"] -= 1
        hunger = min(100.0, hunger + 30)
        play("eat")

# ---------- Меню и крафт ----------
menu_button = pygame.Rect(W // 2 - 50, 6, 100, 34)

def overlay_buttons():
    """Кнопки открытого окна: (действие, подпись, прямоугольник)."""
    if screen_mode == "menu":
        items = [("resume", "ПРОДОЛЖИТЬ"), ("new", "НОВЫЙ МИР"), ("exit", "ВЫХОД")]
        if confirm_new:
            items[1] = ("new", "ТОЧНО? НАЖМИ ЕЩЁ РАЗ")
        return [(key, label, pygame.Rect(W // 2 - 130, H // 2 - 90 + i * 64, 260, 52))
                for i, (key, label) in enumerate(items)]
    rows = []
    width = min(330, W // 2 - 16)
    height = min(48, (H - 140) // 7)
    for i, (result, (source, needed, amount)) in enumerate(RECIPES.items()):
        label = f"{item_names[result]} x{amount}: {item_names[source]} {inventory[source]}/{needed}"
        rect = pygame.Rect(W // 2 - width - 4 + (i % 2) * (width + 8),
                           60 + (i // 2) * (height + 6), width, height)
        rows.append((result, label, rect))
    rows.append(("resume", "ЗАКРЫТЬ", pygame.Rect(W // 2 - 90, 66 + 6 * (height + 6), 180, height)))
    return rows

confirm_new = False

def overlay_press(pos):
    global screen_mode, confirm_new, running, selected_block
    for key, _, rect in overlay_buttons():
        if not rect.collidepoint(pos):
            continue
        if key == "new" and not confirm_new:
            confirm_new = True
            return
        confirm_new = False
        if key == "new":
            new_world()
            screen_mode = "game"
        elif key == "resume":
            screen_mode = "game"
        elif key == "exit":
            running = False
        else:
            selected_block = key
            craft()
        return

def open_screen(mode):
    global screen_mode, confirm_new
    screen_mode, confirm_new = mode, False
    actions.clear()
    touches.clear()
    joystick_vector[:] = 0.0, 0.0
    if mode == "menu":
        save_game()

def draw_overlay_window():
    shade = pygame.Surface((W, H), pygame.SRCALPHA)
    shade.fill((0, 0, 0, 170))
    screen.blit(shade, (0, 0))
    text("MINICRAFT 3D" if screen_mode == "menu" else "КРАФТ", (W // 2, 30), center=True)
    for key, label, rect in overlay_buttons():
        ready = key not in RECIPES or inventory[RECIPES[key][0]] >= RECIPES[key][1]
        pygame.draw.rect(screen, (55, 110, 80) if ready else (75, 55, 55), rect, border_radius=10)
        text(label, rect.center, center=True)
    if pygame.time.get_ticks() < message_until:
        text(message, (W // 2, H - 20), center=True)

def change_range():
    global render_radius
    render_radius = {8: 12, 12: 17}.get(render_radius, 8)
    notify(f"Дальность: {render_radius}")

# ---------- Интерфейс ----------
def text(value, pos, color=(255, 255, 255), center=False):
    img = small.render(value, True, color)
    screen.blit(img, img.get_rect(center=pos) if center else pos)

def draw_sky():
    phase = (day_clock % 120.0) / 120.0
    daylight = max(0.12, (math.sin(phase * math.tau - math.pi / 2) + 1) / 2)
    screen.fill((int(18 + 97 * daylight), int(25 + 160 * daylight), int(55 + 190 * daylight)))
    return daylight

def draw_entities(player_position=None):
    if player_position is None:
        player_position = (px, py, pz)
    player_x, player_y, player_z = player_position
    colors = {"zombie": (45, 145, 65), "skeleton": (220, 220, 205), "sheep": (235, 235, 225),
              "pig": (235, 135, 155), "cow": (105, 75, 55), "wolf": (145, 145, 155),
              "tamed_wolf": (100, 175, 235), "boss": (100, 25, 35)}
    visible_mobs = []
    radius_sq = render_radius * render_radius
    for mob in mobs:
        dx, dz = mob["x"] - player_x, mob["z"] - player_z
        dist_sq = dx * dx + dz * dz
        if dist_sq <= radius_sq:
            visible_mobs.append((dist_sq, mob))
    visible_mobs.sort(key=lambda item: item[0], reverse=True)
    for _, mob in visible_mobs:
        kind = mob["type"]
        color = colors[kind]
        animal = kind not in ("zombie", "skeleton", "boss")
        dark = tuple(c // 2 for c in color)
        top = draw_figure(mob["x"], mob.get("y", 0), mob["z"], True, color,
                          color if animal or kind == "skeleton" else dark, dark,
                          1.7 if kind == "boss" else (0.8 if animal else 1.0), animal)
        if top and not animal:
            sx, sy, u = top
            ratio = max(0, mob["hp"] / mob.get("max_hp", 3))
            pygame.draw.rect(screen, (220, 45, 45), (sx - u // 2, sy - 6, int(u * ratio), 4))
    point = project((builder["x"], site_ground + 1.2, builder["z"]))
    if point:
        sx, sy, depth = point
        s = max(3, min(22, int(100 / depth)))
        pygame.draw.circle(screen, (30, 220, 70), (sx, sy - s), max(3, s // 3))
        pygame.draw.rect(screen, (30, 150, 60), (sx - s // 3, sy - s, 2 * s // 3, s))

weather_particles = [(random.random(), random.random(), random.randint(1, 2))
                     for _ in range(65)]

def draw_overlay(daylight):
    if daylight < 0.6:
        dark = pygame.Surface((W, H), pygame.SRCALPHA)
        dark.fill((8, 12, 38, int((0.6 - daylight) * 220)))
        screen.blit(dark, (0, 0))
    if weather != "clear":
        count = 65 if weather == "storm" else 35
        tick = pygame.time.get_ticks() * (0.000035 if weather == "snow" else 0.00012)
        for i in range(count):
            nx, ny, size_p = weather_particles[i]
            x = int((nx * W + tick * W * (0.35 if weather == "snow" else 1.0)) % W)
            y = int((ny * H + tick * H * (1.0 if weather == "snow" else 2.0)) % H)
            if weather == "snow":
                pygame.draw.circle(screen, (245, 250, 255), (x, y), size_p)
            else:
                pygame.draw.line(screen, (120, 175, 235), (x, y), (x - 5, y + 13), 2)

def draw_ui():
    for rect, item in zip(inventory_rects, inventory_items[inventory_page * 14:]):
        pygame.draw.rect(screen, COLORS.get(item, (180, 180, 180)), rect.inflate(-10, -10))
        chosen = item == selected_block
        pygame.draw.rect(screen, (255, 220, 55) if chosen else (190, 200, 210), rect, 3 if chosen else 1)
        text(str(inventory[item]), (rect.x + 4, rect.y + 2))
        text(item_names[item], (rect.centerx, rect.bottom + 7), center=True)
    pygame.draw.rect(screen, (40, 65, 85), page_rect, border_radius=8)
    text(f"СУМКА {inventory_page + 1}/{pages}", page_rect.center, center=True)
    pygame.draw.circle(screen, (205, 215, 225), joystick_center, joystick_radius, 3)
    knob = [int(c + v * joystick_radius) for c, v in zip(joystick_center, joystick_vector)]
    pygame.draw.circle(screen, (105, 135, 160), knob, int(joystick_radius * 0.43))
    for name, rect in buttons.items():
        pygame.draw.rect(screen, (75, 115, 145) if name in actions else (38, 52, 65), rect, border_radius=12)
        text(labels[name], rect.center, center=True)
    pygame.draw.rect(screen, (45, 35, 35), (12, 42, 180, 18))
    pygame.draw.rect(screen, (210, 45, 55), (12, 42, int(1.8 * player_health), 18))
    text(f"ЗДОРОВЬЕ {player_health}", (200, 44))
    pygame.draw.rect(screen, (45, 35, 35), (320, 42, 120, 18))
    pygame.draw.rect(screen, (205, 130, 40), (320, 42, int(1.2 * hunger), 18))
    text(f"ЕДА {int(hunger)}", (330, 44))
    pygame.draw.rect(screen, (40, 65, 85), menu_button, border_radius=8)
    text("МЕНЮ", menu_button.center, center=True)
    text("НОЧЬ" if is_night() else "ДЕНЬ", (W - 90, 12), (255, 245, 170))
    names = {"clear": "ЯСНО", "rain": "ДОЖДЬ", "snow": "СНЕГ", "storm": "ГРОЗА"}
    text("ПОГОДА: " + names[weather], (W - 160, 54))
    biome = "ПУСТЫНЯ" if px >= 70 else "СНЕЖНЫЕ ГОРЫ" if pz >= 72 else "ЛЕС" if px < 34 else "РАВНИНЫ"
    text("БИОМ: " + biome, (W - 180, 76))
    if pygame.time.get_ticks() < message_until:
        text(message, (W // 2, H // 2 + 40), center=True)
    screen.blit(font.render(f"MINICRAFT 3D | FPS: {int(clock.get_fps())}", True, (255, 255, 255)), (10, 10))

# ---------- Главный цикл ----------
running = True
while running:
    for event in pygame.event.get():
        # Касание не должно повторно срабатывать как клик мыши
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP,
                          pygame.MOUSEMOTION) and getattr(event, "touch", False):
            continue
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                open_screen("menu")
            elif event.key == pygame.K_LEFT:
                yaw -= 0.12
            elif event.key == pygame.K_RIGHT:
                yaw += 0.12
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            last_mouse = mouse_to_screen(event.pos)
            mouse_button = press(last_mouse)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            release(mouse_button)
            mouse_button = None
        elif event.type == pygame.MOUSEMOTION:
            pos = mouse_to_screen(event.pos)
            if mouse_button == "joystick":
                set_joystick(pos)
            elif mouse_button == "camera":
                look(last_mouse, pos)
            last_mouse = pos
        elif event.type == pygame.FINGERDOWN:
            pos = (int(event.x * W), int(event.y * H))
            touches[event.finger_id] = [press(pos), pos]
        elif event.type == pygame.FINGERMOTION and event.finger_id in touches:
            pos = (int(event.x * W), int(event.y * H))
            kind, old = touches[event.finger_id]
            if kind == "joystick":
                set_joystick(pos)
            elif kind == "camera":
                look(old, pos)
            touches[event.finger_id][1] = pos
        elif event.type == pygame.FINGERUP and event.finger_id in touches:
            release(touches.pop(event.finger_id)[0])

    dt = min(clock.tick(60) / 1000.0, 0.05)
    if screen_mode == "game":
        day_clock += dt
        update_weather(dt)
        move_player(dt * 40)
        update_builder(dt * 40)
        update_mobs(dt)
        update_survival(dt)
    daylight = draw_sky()
    player = (px, py, pz)
    aim = aim_point()
    if third_person:
        px, py, pz = camera_position()  # на время отрисовки
    draw_world()
    draw_entities(player)
    cross = project(aim)
    if third_person:
        walking = math.hypot(*joystick_vector) > 0.1 or any(
            pygame.key.get_pressed()[k] for k in (pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d))
        draw_player(*player, walking)
    px, py, pz = player
    if cross:
        pygame.draw.circle(screen, (255, 255, 255), cross[:2], 4, 2)
    draw_overlay(daylight)
    draw_ui()
    if screen_mode != "game":
        draw_overlay_window()
    pygame.display.flip()
    if pygame.time.get_ticks() - last_save_time > 60000:
        save_game()
        last_save_time = pygame.time.get_ticks()

save_game()
pygame.quit()
