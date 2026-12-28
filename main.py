import pygame
import math
import random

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
    "diamond": (40, 230, 220)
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
    "sticks": 0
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

FOV = 500
actions = set()
touches = {}
joystick_center = (90, H - 105)
joystick_radius = 65
camera_touch = None
camera_last = None
dragging = False
last_mouse = None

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
    faces_to_draw = []

    for (bx, by, bz), block in world.items():
        if abs(bx - px) > 22 or abs(bz - pz) > 22:
            continue
        color = COLORS[block]

        for normal, vertices in FACES:
            nx, ny, nz = normal

            # Не рисуем грани, скрытые соседними блоками
            neighbor = (bx + nx, by + ny, bz + nz)
            if neighbor in world:
                continue

            center = (
                bx + 0.5 + nx * 0.5,
                by + 0.5 + ny * 0.5,
                bz + 0.5 + nz * 0.5
            )

            to_camera = (
                px - center[0],
                py - center[1],
                pz - center[2]
            )

            if (nx * to_camera[0] +
                ny * to_camera[1] +
                nz * to_camera[2]) <= 0:
                continue

            points = []
            depths = []

            for vx, vy, vz in vertices:
                p = project((bx + vx, by + vy, bz + vz))

                if p is None:
                    break

                points.append((p[0], p[1]))
                depths.append(p[2])

            if len(points) != 4:
                continue

            shade = 0.72 + (ny * 0.22)
            face_color = tuple(
                min(255, int(c * shade)) for c in color
            )

            faces_to_draw.append(
                (sum(depths) / 4, points, face_color)
            )

    # Дальние грани рисуем первыми
    faces_to_draw.sort(reverse=True, key=lambda f: f[0])

    for depth, points, color in faces_to_draw:
        pygame.draw.polygon(screen, color, points)
        pygame.draw.polygon(screen, (35, 35, 35), points, 1)

def ground_height(x, z):
    bx, bz = math.floor(x), math.floor(z)
    for y in range(80, -1, -1):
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

# Сенсорные кнопки
buttons = {
    "forward": pygame.Rect(105, 668, 60, 55),
    "back": pygame.Rect(65, H-305, 60, 45),
    "left": pygame.Rect(5, H-355, 55, 55),
    "right": pygame.Rect(130, H-355, 55, 55),
    "jump": pygame.Rect(W-85, H-415, 75, 65),
    "mine": pygame.Rect(W-195, H-325, 90, 55),
    "place": pygame.Rect(W-95, H-325, 90, 55),
    "craft": pygame.Rect(W-195, H-405, 180, 55)
}

# Ячейки выбора блоков
inventory_items = ["dirt", "stone", "wood", "coal", "iron", "diamond", "planks", "sticks"]

item_names = {
    "dirt": "Земля",
    "stone": "Камень",
    "wood": "Дерево",
    "coal": "Уголь",
    "iron": "Железо",
    "diamond": "Алмаз",
    "planks": "Доски",
    "sticks": "Палки"
}
item_label_font = pygame.font.Font(None, 18)

inventory_rects = [
    pygame.Rect(10 + i * 82, 85, 76, 65)
    for i in range(len(inventory_items))
]

labels = {
    "forward": "▲",
    "back": "▼",
    "left": "◀",
    "right": "▶",
    "jump": "JUMP",
    "mine": "MINE",
    "place": "PLACE",
    "craft": "КРАФТ"
}

def draw_controls():
    # Панель инвентаря
    for i, item in enumerate(inventory_items):
        rect = inventory_rects[i]

        color = COLORS.get(item, (180, 180, 180))
        pygame.draw.rect(screen, (35, 40, 50), rect, border_radius=8)
        pygame.draw.rect(screen, color, rect.inflate(-12, -12), border_radius=5)

        if item == selected_block:
            pygame.draw.rect(screen, (255, 230, 50), rect, 3, border_radius=8)
        else:
            pygame.draw.rect(screen, (210, 210, 210), rect, 1, border_radius=8)

        count = font.render(str(inventory[item]), True, (255, 255, 255))
        screen.blit(count, (rect.x + 5, rect.y + 5))
        item_label = item_label_font.render(item_names[item], True, (255, 255, 255))
        screen.blit(item_label, item_label.get_rect(center=(rect.centerx, rect.bottom + 12)))


    for name, rect in buttons.items():
        pygame.draw.rect(screen, (45, 55, 65), rect, border_radius=10)
        pygame.draw.rect(screen, (190, 200, 210), rect, 2, border_radius=10)

        text = font.render(labels[name], True, (255, 255, 255))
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
                if inventory.get(selected_block, 0) > 0:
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
    if inventory["wood"] >= 1:
        inventory["wood"] -= 1
        inventory["planks"] += 4
        print("Создано 4 доски!", flush=True)
    else:
        print("Недостаточно дерева!", flush=True)

def handle_button(name):
    if name == "mine":
        ray_action()
    elif name == "place":
        ray_action(True)
    elif name == "craft":
        craft_planks()

def move_player():
    global px, py, pz, velocity_y

    speed = 0.09

    forward = ("forward" in actions or
               pygame.key.get_pressed()[pygame.K_w])
    backward = ("back" in actions or
                pygame.key.get_pressed()[pygame.K_s])
    left = ("left" in actions or
            pygame.key.get_pressed()[pygame.K_a])
    right = ("right" in actions or
             pygame.key.get_pressed()[pygame.K_d])

    dx = 0
    dz = 0

    if forward:
        dx += math.sin(yaw) * speed
        dz += math.cos(yaw) * speed

    if backward:
        dx -= math.sin(yaw) * speed
        dz -= math.cos(yaw) * speed

    if left:
        dx -= math.cos(yaw) * speed
        dz += math.sin(yaw) * speed

    if right:
        dx += math.cos(yaw) * speed
        dz -= math.sin(yaw) * speed

    nx, nz = px + dx, pz + dz

    if 0 < nx < 95:
        px = nx
    if 0 < nz < 95:
        pz = nz

    keys = pygame.key.get_pressed()

    if ("jump" in actions or keys[pygame.K_SPACE]) and abs(velocity_y) < 0.001:
        if py <= ground_height(px, pz) + 1.61:
            velocity_y = 0.18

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
    global selected_block
    for i, rect in enumerate(inventory_rects):
        if rect.collidepoint(pos):
            selected_block = inventory_items[i]
            return True
    return False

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
                    velocity_y = 0.18

        elif event.type == pygame.MOUSEBUTTONDOWN:
            pos = mouse_to_screen(event.pos)
            name = button_at(pos)
            print("RAW:", event.pos,
                  "WINDOW:", pygame.display.get_window_size(),
                  "SCREEN:", (W, H),
                  "TOUCH:", pos,
                  "BUTTON:", name, flush=True)
            if name:
                if name in ("mine", "place"):
                    handle_button(name)
                else:
                    actions.add(name)
            else:
                dragging = True
                last_mouse = pos

        elif event.type == pygame.MOUSEBUTTONUP:
            actions.clear()
            dragging = False
            last_mouse = None

        elif event.type == pygame.MOUSEMOTION and dragging:
            pos = mouse_to_screen(event.pos)

            if last_mouse:
                dx = pos[0] - last_mouse[0]
                dy = pos[1] - last_mouse[1]
                yaw += dx * 0.008
                pitch -= dy * 0.008
                pitch = max(-1.0, min(1.0, pitch))

            last_mouse = pos

        elif event.type == pygame.FINGERDOWN:
            pos = (int(event.x * W), int(event.y * H))
            name = button_at(pos)

            touches[event.finger_id] = pos

            if name in ("mine", "place", "jump"):
                if name in ("mine", "place"):
                    handle_button(name)
                else:
                    actions.add("jump")

            elif name in ("forward", "back", "left", "right"):
                actions.add(name)

            elif pos[0] > W // 2:
                camera_touch = event.finger_id
                camera_last = pos

        elif event.type == pygame.FINGERMOTION:
            pos = (int(event.x * W), int(event.y * H))
            touches[event.finger_id] = pos

            if event.finger_id == camera_touch:
                if camera_last:
                    dx = pos[0] - camera_last[0]
                    dy = pos[1] - camera_last[1]

                    yaw += dx * 0.008
                    pitch -= dy * 0.008
                    pitch = max(-1.0, min(1.0, pitch))

                camera_last = pos

        elif event.type == pygame.FINGERUP:
            touches.pop(event.finger_id, None)
            actions.clear()

            if event.finger_id == camera_touch:
                camera_touch = None
                camera_last = None


    move_player()
    update_builder()
    screen.fill((115, 185, 245))

    draw_world()
    draw_builder()

    draw_controls()

    info = font.render("MINICRAFT 3D | BIG WORLD | FPS: " +
                       str(int(clock.get_fps())), True, (255,255,255))
    screen.blit(info, (10, 10))

    pygame.display.flip()

pygame.quit()
