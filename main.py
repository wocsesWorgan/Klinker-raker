# main.py — «КЛИНКЕР: Ракета на ладони»
# Сборка Android: buildozer android debug

import pygame
import sys
import math
import random
import json
import os
from datetime import datetime

IS_ANDROID = "ANDROID_ARGUMENT" in os.environ

pygame.init()

W, H = 1280, 720
FPS = 60

if IS_ANDROID:
    screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.FULLSCREEN)
else:
    screen = pygame.display.set_mode((W, H))

pygame.display.set_caption("КЛИНКЕР — Ракета на ладони")
clock = pygame.time.Clock()

BG = (7, 10, 16)
PANEL = (14, 20, 28)
PANEL_DARK = (10, 14, 20)
BORDER = (36, 48, 64)
ACCENT = (255, 138, 61)
ACCENT2 = (77, 166, 255)
DANGER = (255, 68, 68)
OK = (57, 211, 83)
GOLD = (255, 210, 122)
TEXT = (233, 239, 246)
MUTED = (125, 136, 150)


def make_font(size, bold=False):
    base = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(base, "fonts", "DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf"),
        os.path.join(base, "app", "fonts", "DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return pygame.font.Font(path, size)
    for name in ("dejavusansmono", "dejavusans", "consolas", "couriernew"):
        try:
            f = pygame.font.SysFont(name, size, bold=bold)
            if f:
                return f
        except Exception:
            pass
    return pygame.font.Font(None, size)


F_HUGE = make_font(64, True)
F_LG = make_font(22, True)
F_MD = make_font(16, True)
F_SM = make_font(13)
F_XS = make_font(11)


def fmt(n):
    if n >= 1e6:
        return f"{n / 1e6:.2f}M"
    if n >= 1e3:
        return f"{n / 1e3:.1f}K"
    return str(int(n))


def draw_text(surf, text, pos, font, color, anchor="topleft"):
    img = font.render(text, True, color)
    r = img.get_rect(**{anchor: pos})
    surf.blit(img, r)
    return r


def rounded_rect(surf, rect, color, radius=8, width=0):
    pygame.draw.rect(surf, color, rect, width=width, border_radius=radius)


def make_upgrades():
    return [
        {"id": "p1", "name": "Усиленный поршень", "desc": "+2 к клику",
         "cost": 20, "bought": False,
         "apply": lambda G: G.__setitem__("click_power", G["click_power"] + 2)},
        {"id": "p2", "name": "Сопло-щель", "desc": "+0.5 тяги/с",
         "cost": 50, "bought": False,
         "apply": lambda G: G.__setitem__("per_sec", G["per_sec"] + 0.5)},
        {"id": "p3", "name": "Топливная смесь", "desc": "+10% к клику",
         "cost": 120, "bought": False,
         "apply": lambda G: G.__setitem__("click_power", G["click_power"] * 1.1)},
        {"id": "p4", "name": "Турбонасос", "desc": "+2 тяги/с",
         "cost": 300, "bought": False,
         "apply": lambda G: G.__setitem__("per_sec", G["per_sec"] + 2)},
        {"id": "p5", "name": "Телеметрия", "desc": "+5% к пассиву",
         "cost": 250, "bought": False,
         "apply": lambda G: G.__setitem__("per_sec", G["per_sec"] * 1.05)},
        {"id": "p6", "name": "Теплоотвод", "desc": "жар медленнее",
         "cost": 180, "bought": False,
         "apply": lambda G: G.__setitem__("heat_mult", G["heat_mult"] * 0.7)},
        {"id": "p7", "name": "Ручной наддув", "desc": "+5 к клику",
         "cost": 400, "bought": False,
         "apply": lambda G: G.__setitem__("click_power", G["click_power"] + 5)},
        {"id": "p8", "name": "Жидкостный контур", "desc": "+12 тяги/с",
         "cost": 2500, "bought": False,
         "apply": lambda G: G.__setitem__("per_sec", G["per_sec"] + 12)},
        {"id": "p9", "name": "Многоступенчатость", "desc": "+25% к клику",
         "cost": 4000, "bought": False,
         "apply": lambda G: G.__setitem__("click_power", G["click_power"] * 1.25)},
        {"id": "p10", "name": "Радиатор", "desc": "жар −50%",
         "cost": 3000, "bought": False,
         "apply": lambda G: G.__setitem__("heat_mult", G["heat_mult"] * 0.5)},
    ]


def make_achievements():
    return [
        {"id": "a1", "name": "Первый запуск", "cond": lambda G: G["launches"] >= 1},
        {"id": "a2", "name": "100 кликов", "cond": lambda G: G["clicks"] >= 100},
        {"id": "a3", "name": "1000 тяги", "cond": lambda G: G["traction"] >= 1000},
        {"id": "a4", "name": "Перегрев", "cond": lambda G: G["heat"] >= 99},
        {"id": "a5", "name": "10 000 тяги", "cond": lambda G: G["traction"] >= 10000},
        {"id": "a6", "name": "3 запуска", "cond": lambda G: G["launches"] >= 3},
        {"id": "a7", "name": "100 тяги/с", "cond": lambda G: G["per_sec"] >= 100},
        {"id": "a8", "name": "Все апгрейды",
         "cond": lambda G: all(u["bought"] for u in G["upgrades"])},
        {"id": "a9", "name": "Лунный контракт",
         "cond": lambda G: any(c["id"] == "c3" and c["done"] for c in G["contracts"])},
        {"id": "a10", "name": "100 телеметрии", "cond": lambda G: G["telemetry"] >= 100},
        {"id": "a11", "name": "500 кликов", "cond": lambda G: G["clicks"] >= 500},
        {"id": "a12", "name": "Легенда КлиНкера", "cond": lambda G: G["launches"] >= 10},
    ]


def make_contracts():
    return [
        {"id": "c1", "name": "Суборбитальный вымпел", "desc": "500 тяги за 120 с",
         "need": 500, "reward": 1, "time": 120, "active": False, "done": False},
        {"id": "c2", "name": "Орбитальный вымпел", "desc": "2500 тяги за 180 с",
         "need": 2500, "reward": 3, "time": 180, "active": False, "done": False},
        {"id": "c3", "name": "Лунный грунт", "desc": "12000 тяги за 240 с",
         "need": 12000, "reward": 6, "time": 240, "active": False, "done": False},
        {"id": "c4", "name": "Марсианская станция", "desc": "60000 тяги за 300 с",
         "need": 60000, "reward": 15, "time": 300, "active": False, "done": False},
    ]


CHAPTERS = [
    {"id": 1, "num": "ГЛАВА I", "title": "Первый запуск", "unlock": 1,
     "text": "Космодром ожил. Ты нажал первую кнопку, и ржавый насос выдал первую тягу. Батя усмехнулся в усы."},
    {"id": 2, "num": "ГЛАВА II", "title": "Суборбита", "unlock": 3,
     "text": "Ракета пробила облака. Рита на вышке отставила кружку — впервые за год."},
    {"id": 3, "num": "ГЛАВА III", "title": "Орбита", "unlock": 5,
     "text": "Вымпел на орбите. Гелиос прислал письмо. КЛИН зафиксировал подозрительную активность в сети."},
    {"id": 4, "num": "ГЛАВА IV", "title": "Луна", "unlock": 8,
     "text": "Лунный грунт в ангаре. Батя долго молчал, потом сказал: «Я это видел в шестьдесят девятом»."},
    {"id": 5, "num": "ГЛАВА V", "title": "Марс", "unlock": 12,
     "text": "Красная планета в прицеле. Космодром «Клинкер» снова в игре. Степь помнит."},
]


def _fn_storm(G):
    if random.random() < 0.5:
        G["telemetry"] += 2
    else:
        G["traction"] = max(0, G["traction"] - 150)


def _fn_storm_wait(G):
    G["per_sec"] *= 0.9


def _fn_inspector_pay(G):
    G["traction"] = max(0, G["traction"] - 300)


def _fn_inspector_docs(G):
    if random.random() < 0.5:
        G["telemetry"] += 1
    else:
        G["traction"] = max(0, G["traction"] - 500)


def _fn_helios_accept(G):
    G["telemetry"] += 5
    G["per_sec"] *= 0.8


def _fn_noop(G):
    pass


def _fn_comet(G):
    if random.random() < 0.35:
        G["telemetry"] += 10


EVENTS = [
    {"title": "Песчаная буря",
     "text": "Ветер поднял песок. Пассивная тяга падает. Переждать или запускать в бурю?",
     "choices": [
         {"label": "Переждать бурю", "fn": _fn_storm_wait},
         {"label": "Запускать в бурю", "fn": _fn_storm},
     ]},
    {"title": "Инспектор",
     "text": "На космодром приехал инспектор. Заплатить или показать документы?",
     "choices": [
         {"label": "Заплатить 300 тяги", "fn": _fn_inspector_pay},
         {"label": "Показать документы", "fn": _fn_inspector_docs},
     ]},
    {"title": "Гелиос: реклама",
     "text": "Корпорация «Гелиос» предлагает партнёрство: +5 телеметрии, но −20% к пассиву навсегда.",
     "choices": [
         {"label": "Принять", "fn": _fn_helios_accept},
         {"label": "Отказаться", "fn": _fn_noop},
     ]},
    {"title": "Комета",
     "text": "В небе видна комета. Поймаешь — получишь 10 телеметрии.",
     "choices": [
         {"label": "Попытаться поймать", "fn": _fn_comet},
         {"label": "Проигнорировать", "fn": _fn_noop},
     ]},
]


def new_state():
    return {
        "traction": 0.0,
        "telemetry": 0,
        "click_power": 1.0,
        "per_sec": 0.0,
        "heat": 0.0,
        "heat_max": 100.0,
        "heat_mult": 1.0,
        "launches": 0,
        "clicks": 0,
        "current_chapter": 1,
        "current_tab": "upg",
        "upgrades": make_upgrades(),
        "achievements": make_achievements(),
        "contracts": make_contracts(),
        "unlocked_achv": [],
        "active_contract": None,
        "contract_time_left": 0.0,
        "last_tick": 0.0,
        "event_cooldown": 30.0,
        "toasts": [],
        "float_texts": [],
        "particles": [],
        "event_modal": None,
        "tutorial_done": True,
        "first_click_done": False,
        "screen": "title",
        "speech_text": "«Ну что, инженер. Начинаем смену. Качай насос.»",
        "ticker": "Степь. Ангар. Один насос. Поехали.",
    }


G = new_state()

BASE_LAUNCH_COST = 15
LAUNCH_COST_MULT = 1.2


def get_launch_cost(G):
    return math.ceil(BASE_LAUNCH_COST * (LAUNCH_COST_MULT ** G["launches"]))


def get_next_launch_cost(G):
    return math.ceil(BASE_LAUNCH_COST * (LAUNCH_COST_MULT ** (G["launches"] + 1)))


def get_save_path():
    if IS_ANDROID:
        priv = os.environ.get("ANDROID_PRIVATE") or os.environ.get("ANDROID_APP_PATH") or "."
        return os.path.join(priv, "klinker_save.json")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "klinker_save.json")


SAVE_FILE = get_save_path()
SAVE_VERSION = 3


def save_game(G):
    data = {
        "v": SAVE_VERSION,
        "ts": int(datetime.now().timestamp() * 1000),
        "traction": G["traction"],
        "telemetry": G["telemetry"],
        "click_power": G["click_power"],
        "per_sec": G["per_sec"],
        "heat_mult": G["heat_mult"],
        "launches": G["launches"],
        "clicks": G["clicks"],
        "current_chapter": G["current_chapter"],
        "bought": [u["id"] for u in G["upgrades"] if u["bought"]],
        "unlocked": G["unlocked_achv"],
        "contracts": [{"id": c["id"], "done": c["done"]} for c in G["contracts"]],
        "first_click_done": G["first_click_done"],
    }
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print("save failed:", e)
        return False


def load_game():
    if not os.path.exists(SAVE_FILE):
        return None
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
    except Exception as e:
        print("load failed:", e)
        return None
    G2 = new_state()
    G2["traction"] = d.get("traction", 0)
    G2["telemetry"] = d.get("telemetry", 0)
    G2["click_power"] = d.get("click_power", 1)
    G2["per_sec"] = d.get("per_sec", 0)
    G2["heat_mult"] = d.get("heat_mult", 1)
    G2["launches"] = d.get("launches", 0)
    G2["clicks"] = d.get("clicks", 0)
    G2["current_chapter"] = d.get("current_chapter", 1)
    G2["first_click_done"] = d.get("first_click_done", False)
    for uid in d.get("bought", []):
        for u in G2["upgrades"]:
            if u["id"] == uid:
                u["bought"] = True
    G2["unlocked_achv"] = d.get("unlocked", [])
    for cd in d.get("contracts", []):
        for c in G2["contracts"]:
            if c["id"] == cd["id"] and cd.get("done"):
                c["done"] = True
    return G2


def reset_save():
    if os.path.exists(SAVE_FILE):
        try:
            os.remove(SAVE_FILE)
        except Exception:
            pass


stars = [{
    "x": random.randint(0, W),
    "y": random.randint(0, H),
    "r": random.uniform(0.5, 1.8),
    "p": random.uniform(0, math.pi * 2),
    "s": random.uniform(0.005, 0.025),
} for _ in range(180)]


def draw_stars(surf, t):
    for st in stars:
        a = 0.35 + 0.65 * abs(math.sin(st["p"] + t * st["s"]))
        c = (int(200 * a), int(220 * a), int(255 * a))
        pygame.draw.circle(surf, c, (int(st["x"]), int(st["y"])), max(1, int(st["r"])))


def spawn_burst(G, x, y, n, color, speed=4, up=1.5, size=2.4):
    for _ in range(n):
        a = random.uniform(0, math.pi * 2)
        sp = speed * random.uniform(0.5, 1.5)
        G["particles"].append({
            "x": x, "y": y,
            "vx": math.cos(a) * sp,
            "vy": math.sin(a) * sp - up,
            "life": 1.0, "decay": 0.016,
            "color": color,
            "r": random.uniform(1, size),
            "gravity": 0.12,
        })


def update_particles(G):
    for p in G["particles"][:]:
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["vy"] += p["gravity"]
        p["life"] -= p["decay"]
        if p["life"] <= 0:
            G["particles"].remove(p)


def draw_particles(surf, G):
    for p in G["particles"]:
        a = max(0, p["life"])
        c = p["color"]
        s = pygame.Surface((int(p["r"] * 4) + 2, int(p["r"] * 4) + 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*c, int(255 * a)), (s.get_width() // 2, s.get_height() // 2), int(p["r"]))
        surf.blit(s, (int(p["x"] - s.get_width() // 2), int(p["y"] - s.get_height() // 2)))


def add_float(G, x, y, text):
    G["float_texts"].append({"x": x, "y": y, "text": text, "life": 1.2})


def update_floats(G, dt):
    for f in G["float_texts"][:]:
        f["y"] -= 40 * dt
        f["life"] -= dt
        if f["life"] <= 0:
            G["float_texts"].remove(f)


def draw_floats(surf, G):
    for f in G["float_texts"]:
        a = max(0, min(1, f["life"]))
        c = (255, int(180 * a), int(100 * a))
        draw_text(surf, f["text"], (f["x"], f["y"]), F_MD, c, anchor="center")


def add_toast(G, msg, icon=""):
    G["toasts"].append({"msg": (icon + " " if icon else "") + msg, "life": 3.0})


def update_toasts(G, dt):
    for t in G["toasts"][:]:
        t["life"] -= dt
        if t["life"] <= 0:
            G["toasts"].remove(t)


def set_speech(G, text):
    G["speech_text"] = f"«{text}»"


def draw_panel(surf, rect, fill=PANEL, border=BORDER):
    pygame.draw.rect(surf, fill, rect)
    pygame.draw.rect(surf, border, rect, 1)


def draw_rocket(surf, cx, cy, size, overheat=False):
    s = size
    if not overheat:
        flicker = random.uniform(0.85, 1.15)
        flame_h = s * 0.42 * flicker
        pts = [
            (cx - s * 0.16, cy + s * 0.40),
            (cx + s * 0.16, cy + s * 0.40),
            (cx + s * 0.08, cy + s * 0.40 + flame_h * 0.55),
            (cx, cy + s * 0.40 + flame_h),
            (cx - s * 0.08, cy + s * 0.40 + flame_h * 0.55),
        ]
        pygame.draw.polygon(surf, (255, 180, 60), pts)
        pts2 = [
            (cx - s * 0.07, cy + s * 0.40),
            (cx + s * 0.07, cy + s * 0.40),
            (cx, cy + s * 0.40 + flame_h * 0.55),
        ]
        pygame.draw.polygon(surf, (255, 240, 200), pts2)
    for sign in (-1, 1):
        pts = [
            (cx + sign * s * 0.22, cy + s * 0.28),
            (cx + sign * s * 0.44, cy + s * 0.50),
            (cx + sign * s * 0.22, cy + s * 0.42),
        ]
        pygame.draw.polygon(surf, (196, 43, 28), pts)
    body_pts = [
        (cx - s * 0.22, cy + s * 0.42),
        (cx - s * 0.22, cy - s * 0.15),
        (cx - s * 0.12, cy - s * 0.32),
        (cx, cy - s * 0.42),
        (cx + s * 0.12, cy - s * 0.32),
        (cx + s * 0.22, cy - s * 0.15),
        (cx + s * 0.22, cy + s * 0.42),
    ]
    pygame.draw.polygon(surf, (220, 230, 240), body_pts)
    hl = [
        (cx - s * 0.18, cy + s * 0.40),
        (cx - s * 0.18, cy - s * 0.14),
        (cx - s * 0.08, cy - s * 0.30),
        (cx - s * 0.02, cy - s * 0.36),
        (cx - s * 0.02, cy + s * 0.40),
    ]
    pygame.draw.polygon(surf, (248, 252, 255), hl)
    nose = [
        (cx - s * 0.12, cy - s * 0.32),
        (cx, cy - s * 0.42),
        (cx + s * 0.12, cy - s * 0.32),
    ]
    pygame.draw.polygon(surf, (230, 57, 70), nose)
    pygame.draw.circle(surf, (13, 27, 42), (int(cx), int(cy - s * 0.10)), int(s * 0.075))
    pygame.draw.circle(surf, (143, 163, 184), (int(cx), int(cy - s * 0.10)), int(s * 0.075), 2)
    pygame.draw.circle(surf, (200, 220, 240), (int(cx - s * 0.03), int(cy - s * 0.13)), max(1, int(s * 0.02)))


def draw_instructor(surf, cx, cy, size):
    s = size
    pygame.draw.polygon(surf, (74, 90, 58), [
        (cx - s * 0.55, cy + s * 0.60), (cx - s * 0.55, cy + s * 0.35),
        (cx - s * 0.30, cy + s * 0.28), (cx + s * 0.30, cy + s * 0.28),
        (cx + s * 0.55, cy + s * 0.35), (cx + s * 0.55, cy + s * 0.60),
    ])
    pygame.draw.rect(surf, (176, 136, 96), (cx - s * 0.10, cy + s * 0.18, s * 0.20, s * 0.15))
    pygame.draw.ellipse(surf, (232, 200, 160),
                        (cx - s * 0.30, cy - s * 0.15, s * 0.60, s * 0.45))
    pygame.draw.ellipse(surf, (192, 154, 112), (cx - s * 0.38, cy + s * 0.02, s * 0.10, s * 0.16))
    pygame.draw.ellipse(surf, (192, 154, 112), (cx + s * 0.28, cy + s * 0.02, s * 0.10, s * 0.16))
    eye_y = cy + s * 0.04
    pygame.draw.ellipse(surf, (255, 255, 255), (cx - s * 0.18, eye_y - s * 0.04, s * 0.12, s * 0.09))
    pygame.draw.ellipse(surf, (255, 255, 255), (cx + s * 0.06, eye_y - s * 0.04, s * 0.12, s * 0.09))
    pygame.draw.circle(surf, (77, 166, 255), (int(cx - s * 0.12), int(eye_y)), max(1, int(s * 0.03)))
    pygame.draw.circle(surf, (77, 166, 255), (int(cx + s * 0.12), int(eye_y)), max(1, int(s * 0.03)))
    pygame.draw.circle(surf, (0, 0, 0), (int(cx - s * 0.12), int(eye_y)), max(1, int(s * 0.015)))
    pygame.draw.circle(surf, (0, 0, 0), (int(cx + s * 0.12), int(eye_y)), max(1, int(s * 0.015)))
    pygame.draw.line(surf, (90, 64, 48), (cx - s * 0.18, eye_y - s * 0.10), (cx - s * 0.06, eye_y - s * 0.12), 3)
    pygame.draw.line(surf, (90, 64, 48), (cx + s * 0.06, eye_y - s * 0.12), (cx + s * 0.18, eye_y - s * 0.10), 3)
    pygame.draw.polygon(surf, (170, 130, 90), [
        (cx - s * 0.02, cy + s * 0.05), (cx + s * 0.02, cy + s * 0.05), (cx, cy + s * 0.15),
    ])
    pygame.draw.polygon(surf, (74, 53, 32), [
        (cx - s * 0.22, cy + s * 0.18), (cx - s * 0.12, cy + s * 0.14),
        (cx, cy + s * 0.17), (cx + s * 0.12, cy + s * 0.14),
        (cx + s * 0.22, cy + s * 0.18), (cx + s * 0.12, cy + s * 0.21),
        (cx, cy + s * 0.19), (cx - s * 0.12, cy + s * 0.21),
    ])
    pygame.draw.arc(surf, (138, 90, 58), (cx - s * 0.10, cy + s * 0.18, s * 0.20, s * 0.10), 3.5, 5.8, 2)
    pygame.draw.polygon(surf, (58, 74, 92), [
        (cx - s * 0.36, cy - s * 0.14), (cx - s * 0.30, cy - s * 0.38),
        (cx - s * 0.05, cy - s * 0.46), (cx + s * 0.05, cy - s * 0.46),
        (cx + s * 0.30, cy - s * 0.38), (cx + s * 0.36, cy - s * 0.14),
    ])
    pygame.draw.polygon(surf, (14, 20, 28), [
        (cx - s * 0.42, cy - s * 0.16), (cx - s * 0.32, cy - s * 0.05),
        (cx + s * 0.32, cy - s * 0.05), (cx + s * 0.42, cy - s * 0.16),
    ])
    pygame.draw.circle(surf, (196, 43, 28), (int(cx), int(cy - s * 0.28)), max(2, int(s * 0.06)))
    pygame.draw.polygon(surf, (255, 210, 122), [
        (cx - s * 0.025, cy - s * 0.30), (cx + s * 0.03, cy - s * 0.28), (cx - s * 0.025, cy - s * 0.26),
    ])


def draw_heat_ring(surf, cx, cy, radius, fraction):
    if fraction >= 0.85:
        color = DANGER
    elif fraction >= 0.6:
        color = GOLD
    else:
        color = OK
    rect = pygame.Rect(cx - radius, cy - radius, radius * 2, radius * 2)
    pygame.draw.circle(surf, (36, 48, 64), (cx, cy), radius, 6)
    if fraction > 0.005:
        start = math.pi / 2 - fraction * 2 * math.pi
        stop = math.pi / 2
        try:
            pygame.draw.arc(surf, color, rect, start, stop, 6)
        except Exception:
            pass


def draw_clicker(surf, G, cx, cy, radius):
    heat_frac = min(1.0, G["heat"] / G["heat_max"])
    draw_heat_ring(surf, cx, cy, radius + 8, heat_frac)
    overheat = G["heat"] >= 100
    fill = (14, 20, 28) if not overheat else (60, 10, 10)
    pygame.draw.circle(surf, fill, (cx, cy), radius)
    border_col = DANGER if overheat else ACCENT
    pygame.draw.circle(surf, border_col, (cx, cy), radius, 2)
    if not overheat:
        s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (255, 138, 61, 20), (radius, radius), radius)
        surf.blit(s, (cx - radius, cy - radius))
    draw_rocket(surf, cx, cy + 10, radius * 1.15, overheat=overheat)
    draw_text(surf, f"+{fmt(G['click_power'])}", (cx, cy - radius + 24), F_SM, MUTED, anchor="center")
    draw_text(surf, "КАЧАЙ ТЯГУ", (cx, cy + radius - 24), F_SM, ACCENT, anchor="center")
    if not G["first_click_done"]:
        pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 300)
        col = (int(255 * pulse), int(138 * pulse), int(61 * pulse))
        pygame.draw.circle(surf, col, (cx, cy), radius + 24, 2)


def draw_launch_button(surf, G, cx, cy):
    cost = get_launch_cost(G)
    can_launch = G["traction"] >= cost
    rect = pygame.Rect(cx - 170, cy - 34, 340, 68)
    fill = (22, 32, 44)
    border = ACCENT if can_launch else (43, 58, 77)
    rounded_rect(surf, rect, fill, 10)
    frac = min(1.0, G["traction"] / cost) if cost > 0 else 1
    if frac > 0:
        fill_w = int(rect.w * frac)
        s = pygame.Surface((fill_w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(s, (255, 138, 61, 90), (0, 0, fill_w, rect.h), border_radius=10)
        surf.blit(s, rect.topleft)
    rounded_rect(surf, rect, border, 10, width=2 if can_launch else 1)
    text = f"ЗАПУСК  ·  {cost} ТЯГИ"
    col = ACCENT if can_launch else MUTED
    draw_text(surf, text, (cx, cy - 2), F_MD, col, anchor="center")
    if G["launches"] == 0:
        hint = "первый запуск"
    else:
        hint = f"следующий: {get_next_launch_cost(G)}"
    draw_text(surf, hint, (cx, cy + 44), F_XS, MUTED, anchor="center")
    return rect


def draw_topbar(surf, G):
    draw_panel(surf, pygame.Rect(0, 0, W, 60))
    x = 16
    stats = [
        ("ТЯГА", fmt(G["traction"]), ACCENT),
        ("В СЕКУНДУ", fmt(G["per_sec"]), TEXT),
        ("ТЕЛЕМЕТРИЯ", fmt(G["telemetry"]), ACCENT2),
        ("ЗАПУСКОВ", str(G["launches"]), TEXT),
    ]
    for label, val, col in stats:
        draw_text(surf, label, (x, 10), F_XS, MUTED)
        draw_text(surf, val, (x, 26), F_MD, col)
        x += 130
    hx = x + 10
    hw = W - hx - 140
    draw_text(surf, "ЖАР", (hx, 6), F_XS, MUTED)
    hp = min(100, int(G["heat"]))
    draw_text(surf, f"{hp}%", (hx + 40, 6), F_XS, DANGER if hp >= 85 else MUTED)
    bar = pygame.Rect(hx, 30, hw, 8)
    pygame.draw.rect(surf, (26, 36, 50), bar, border_radius=4)
    frac = G["heat"] / G["heat_max"]
    if frac > 0:
        fill_w = int(hw * frac)
        c = OK if frac < 0.6 else GOLD if frac < 0.85 else DANGER
        pygame.draw.rect(surf, c, (bar.x, bar.y, fill_w, 8), border_radius=4)
    draw_text(surf, "СОХР.", (W - 100, 24), F_XS, MUTED)
    pygame.draw.circle(surf, OK, (W - 40, 32), 4)


def draw_left_panel(surf, G):
    draw_panel(surf, pygame.Rect(0, 60, 240, H - 60))
    card = pygame.Rect(16, 76, 208, 200)
    rounded_rect(surf, card, PANEL_DARK, 10)
    rounded_rect(surf, card, BORDER, 10, width=1)
    draw_instructor(surf, 120, 165, 140)
    draw_text(surf, "БАТЯ", (120, 232), F_SM, ACCENT, anchor="center")
    draw_text(surf, "главный техник", (120, 250), F_XS, MUTED, anchor="center")

    speech_rect = pygame.Rect(16, 288, 208, 70)
    rounded_rect(surf, speech_rect, PANEL_DARK, 8)
    pygame.draw.rect(surf, ACCENT, (16, 288, 3, 70))
    words = G["speech_text"].split()
    line = ""
    ly = 298
    for w in words:
        test = line + (" " if line else "") + w
        if F_XS.size(test)[0] > 196:
            draw_text(surf, line, (26, ly), F_XS, TEXT)
            ly += 16
            line = w
        else:
            line = test
    if line:
        draw_text(surf, line, (26, ly), F_XS, TEXT)

    story_y = 372
    draw_text(surf, "ИСТОРИЯ КОСМОДРОМА", (16, story_y), F_XS, ACCENT2)
    story_y += 20
    for ch in CHAPTERS:
        unlocked = G["launches"] >= ch["unlock"]
        bg = PANEL_DARK if unlocked else (8, 11, 16)
        accent = ACCENT if unlocked else BORDER
        title_col = TEXT if unlocked else MUTED
        item = pygame.Rect(16, story_y, 208, 38)
        rounded_rect(surf, item, bg, 6)
        pygame.draw.rect(surf, accent, (16, story_y, 2, 38))
        draw_text(surf, ch["num"], (24, story_y + 4), F_XS, ACCENT)
        title = ch["title"] if unlocked else "🔒 " + ch["title"]
        draw_text(surf, title, (24, story_y + 18), F_XS, title_col)
        story_y += 44


def draw_right_panel(surf, G):
    panel_x = W - 360
    draw_panel(surf, pygame.Rect(panel_x, 60, 360, H - 60))
    tabs = [("upg", "АПГРЕЙДЫ"), ("con", "КОНТРАКТЫ"), ("ach", "ДОСТИЖ."), ("sta", "СТАТЫ")]
    tab_w = 360 // len(tabs)
    clickables = []
    for i, (tid, label) in enumerate(tabs):
        tr = pygame.Rect(panel_x + i * tab_w, 60, tab_w, 40)
        active = G["current_tab"] == tid
        bg = (16, 24, 34) if active else (10, 15, 22)
        pygame.draw.rect(surf, bg, tr)
        if active:
            pygame.draw.rect(surf, ACCENT, (tr.x, tr.bottom - 2, tr.w, 2))
        draw_text(surf, label, tr.center, F_XS, ACCENT if active else MUTED, anchor="center")
        clickables.append((tr, lambda tid=tid: G.__setitem__("current_tab", tid)))
    y = 100
    if G["current_tab"] == "upg":
        draw_upgrades(surf, G, panel_x, y, clickables)
    elif G["current_tab"] == "con":
        draw_contracts(surf, G, panel_x, y, clickables)
    elif G["current_tab"] == "ach":
        draw_achievements(surf, G, panel_x, y)
    elif G["current_tab"] == "sta":
        draw_stats(surf, G, panel_x, y)
    return clickables


def draw_upgrades(surf, G, panel_x, y, clickables):
    row_h = 48
    for i, u in enumerate(G["upgrades"]):
        ry = y + 8 + i * row_h
        if ry + row_h > H:
            break
        rect = pygame.Rect(panel_x + 12, ry, 336, row_h - 6)
        aff = G["traction"] >= u["cost"] and not u["bought"]
        border = ACCENT if aff else BORDER
        bg = (16, 24, 34) if aff else PANEL_DARK
        rounded_rect(surf, rect, bg, 6)
        rounded_rect(surf, rect, border, 6, width=1)
        draw_text(surf, u["name"], (panel_x + 22, ry + 6), F_SM, TEXT if not u["bought"] else MUTED)
        draw_text(surf, u["desc"], (panel_x + 22, ry + 24), F_XS, MUTED)
        btn = pygame.Rect(rect.right - 96, ry + 8, 84, 26)
        btn_bg = ACCENT if aff else (22, 32, 44)
        rounded_rect(surf, btn, btn_bg, 4)
        rounded_rect(surf, btn, ACCENT if aff else BORDER, 4, width=1)
        text = "КУПЛЕНО" if u["bought"] else fmt(u["cost"])
        col = BG if aff else (MUTED if u["bought"] else ACCENT)
        draw_text(surf, text, btn.center, F_XS, col, anchor="center")
        if not u["bought"]:
            clickables.append((btn, lambda uid=u["id"]: try_buy_upgrade(G, uid)))


def draw_contracts(surf, G, panel_x, y, clickables):
    row_h = 78
    for i, c in enumerate(G["contracts"]):
        ry = y + 8 + i * row_h
        if ry + row_h > H:
            break
        rect = pygame.Rect(panel_x + 12, ry, 336, row_h - 8)
        rounded_rect(surf, rect, PANEL_DARK, 6)
        rounded_rect(surf, rect, BORDER, 6, width=1)
        draw_text(surf, c["name"], (panel_x + 22, ry + 6), F_SM, TEXT)
        draw_text(surf, c["desc"] + f"  ·  +{c['reward']} тел.", (panel_x + 22, ry + 26), F_XS, MUTED)
        btn = pygame.Rect(rect.right - 96, ry + 12, 84, 30)
        if c["done"]:
            text, btn_bg, col, enabled = "ГОТОВО", (16, 40, 20), OK, False
        elif c["active"]:
            text, btn_bg, col, enabled = f"{int(G['contract_time_left'])}с", (60, 40, 10), GOLD, False
        elif G["active_contract"]:
            text, btn_bg, col, enabled = "ЗАНЯТО", (22, 32, 44), MUTED, False
        else:
            text, btn_bg, col, enabled = "ВЗЯТЬ", (40, 22, 8), ACCENT, True
        rounded_rect(surf, btn, btn_bg, 4)
        rounded_rect(surf, btn, BORDER, 4, width=1)
        draw_text(surf, text, btn.center, F_XS, col, anchor="center")
        if enabled:
            clickables.append((btn, lambda cid=c["id"]: try_take_contract(G, cid)))


def draw_achievements(surf, G, panel_x, y):
    cols = 3
    cell_w = 106
    cell_h = 88
    padding = 8
    for i, a in enumerate(G["achievements"]):
        col = i % cols
        row = i // cols
        x = panel_x + 16 + col * (cell_w + padding)
        cy = y + 8 + row * (cell_h + padding)
        unlocked = a["id"] in G["unlocked_achv"]
        rect = pygame.Rect(x, cy, cell_w, cell_h)
        rounded_rect(surf, rect, (16, 24, 34) if unlocked else (10, 14, 20), 6)
        rounded_rect(surf, rect, ACCENT if unlocked else BORDER, 6, width=1)
        draw_text(surf, a["name"], (rect.centerx, rect.bottom - 14), F_XS,
                  ACCENT if unlocked else MUTED, anchor="center")


def draw_stats(surf, G, panel_x, y):
    unlocked_count = len(G["unlocked_achv"])
    up_count = sum(1 for u in G["upgrades"] if u["bought"])
    con_count = sum(1 for c in G["contracts"] if c["done"])
    stats = [
        ("Всего кликов", G["clicks"]),
        ("Запусков", G["launches"]),
        ("Тяга/с", f"{G['per_sec']:.1f}"),
        ("Телеметрия", G["telemetry"]),
        ("Достижений", f"{unlocked_count}/{len(G['achievements'])}"),
        ("Апгрейдов", f"{up_count}/{len(G['upgrades'])}"),
        ("Контрактов", f"{con_count}/{len(G['contracts'])}"),
        ("Глава", f"{G['current_chapter']}/{len(CHAPTERS)}"),
    ]
    for i, (l, v) in enumerate(stats):
        ry = y + 8 + i * 36
        rect = pygame.Rect(panel_x + 12, ry, 336, 32)
        rounded_rect(surf, rect, PANEL_DARK, 4)
        draw_text(surf, l, (rect.x + 12, rect.centery), F_XS, MUTED, anchor="midleft")
        draw_text(surf, str(v), (rect.right - 12, rect.centery), F_MD, TEXT, anchor="midright")


def draw_toasts(surf, G):
    for i, t in enumerate(G["toasts"]):
        tw, th = 280, 36
        x = W - tw - 16
        y = 76 + i * (th + 6)
        s = pygame.Surface((tw, th), pygame.SRCALPHA)
        pygame.draw.rect(s, (14, 20, 28, 240), (0, 0, tw, th), border_radius=6)
        pygame.draw.rect(s, (255, 138, 61, 255), (0, 0, 3, th))
        pygame.draw.rect(s, (255, 138, 61, 100), (0, 0, tw, th), 1, border_radius=6)
        surf.blit(s, (x, y))
        draw_text(surf, t["msg"], (x + 14, y + th // 2), F_XS, TEXT, anchor="midleft")


def draw_event_modal(surf, G):
    if not G["event_modal"]:
        return []
    modal = G["event_modal"]
    dim = pygame.Surface((W, H), pygame.SRCALPHA)
    dim.fill((0, 0, 0, 200))
    surf.blit(dim, (0, 0))
    box_w, box_h = 480, 300
    bx = (W - box_w) // 2
    by = (H - box_h) // 2
    rounded_rect(surf, pygame.Rect(bx, by, box_w, box_h), PANEL, 12)
    rounded_rect(surf, pygame.Rect(bx, by, box_w, box_h), ACCENT, 12, width=2)
    draw_text(surf, modal["title"], (bx + 24, by + 20), F_LG, ACCENT)
    words = modal["text"].split()
    line = ""
    y = by + 60
    for w in words:
        test = line + (" " if line else "") + w
        if F_SM.size(test)[0] > box_w - 48:
            draw_text(surf, line, (bx + 24, y), F_SM, TEXT)
            y += 22
            line = w
        else:
            line = test
    if line:
        draw_text(surf, line, (bx + 24, y), F_SM, TEXT)
    btn_y = by + box_h - 60 * len(modal["choices"]) - 10
    clickables = []
    for i, ch in enumerate(modal["choices"]):
        r = pygame.Rect(bx + 24, btn_y + i * 56, box_w - 48, 48)
        rounded_rect(surf, r, PANEL_DARK, 8)
        rounded_rect(surf, r, BORDER, 8, width=1)
        draw_text(surf, ch["label"], (r.x + 16, r.centery), F_SM, TEXT, anchor="midleft")
        clickables.append((r, lambda c=ch: choose_event(G, c)))
    return clickables


def choose_event(G, choice):
    choice["fn"](G)
    G["event_modal"] = None


def try_buy_upgrade(G, uid):
    for u in G["upgrades"]:
        if u["id"] == uid and not u["bought"] and G["traction"] >= u["cost"]:
            G["traction"] -= u["cost"]
            u["bought"] = True
            u["apply"](G)
            add_toast(G, f"Куплено: {u['name']}")
            set_speech(G, "Хороший выбор.")
            return


def try_take_contract(G, cid):
    if G["active_contract"]:
        return
    for c in G["contracts"]:
        if c["id"] == cid and not c["done"] and not c["active"]:
            c["active"] = True
            G["active_contract"] = c
            G["contract_time_left"] = c["time"]
            add_toast(G, f"Контракт взят: {c['name']}")
            return


def check_achievements(G):
    for a in G["achievements"]:
        if a["id"] not in G["unlocked_achv"] and a["cond"](G):
            G["unlocked_achv"].append(a["id"])
            add_toast(G, f"Достижение: {a['name']}")
            add_float(G, W - 200, 400, f"[{a['name']}]")


def handle_click(G, mx, my):
    if G["event_modal"]:
        return
    cx, cy = 580, 340
    dx = mx - cx
    dy = my - cy
    if dx * dx + dy * dy <= 140 * 140:
        if G["heat"] >= 100:
            add_toast(G, "Перегрев! Дай насосу остыть.")
            return
        gain = G["click_power"]
        G["traction"] += gain
        G["clicks"] += 1
        G["heat"] = min(G["heat_max"], G["heat"] + 6 * G["heat_mult"])
        spawn_burst(G, mx, my, 10, ACCENT)
        add_float(G, mx, my - 20, f"+{fmt(gain)}")
        G["first_click_done"] = True
        return
    lx, ly = 580, 620
    if abs(mx - lx) <= 170 and abs(my - ly) <= 34:
        cost = get_launch_cost(G)
        if G["traction"] < cost:
            return
        G["traction"] -= cost
        G["launches"] += 1
        G["telemetry"] += 1
        G["heat"] = min(G["heat_max"], G["heat"] + 25)
        spawn_burst(G, lx, ly - 100, 40, GOLD, speed=5)
        spawn_burst(G, lx, ly - 60, 20, ACCENT, speed=3)
        add_toast(G, f"Ракета ушла! Следующая цена: {get_next_launch_cost(G)}")
        set_speech(G, f"Хорош. Но следующий старт — {get_next_launch_cost(G)} тяги.")
        for ch in CHAPTERS:
            if G["launches"] >= ch["unlock"] and G["current_chapter"] < ch["id"]:
                G["current_chapter"] = ch["id"]
                add_toast(G, f"Открыта {ch['num']}: {ch['title']}")
                set_speech(G, ch["text"])
        check_achievements(G)
        if random.random() < 0.35 and not G["event_modal"]:
            G["event_modal"] = random.choice(EVENTS)


_GRAD_SURF = None


def get_title_bg():
    global _GRAD_SURF
    if _GRAD_SURF is None:
        _GRAD_SURF = pygame.Surface((W, H))
        for y in range(H):
            c = int(10 + 20 * (1 - y / H))
            pygame.draw.line(_GRAD_SURF, (c // 2, c, c + 10), (0, y), (W, y))
    return _GRAD_SURF


TITLE_BTN_PLAY = pygame.Rect(W // 2 - 140, 350, 280, 60)
TITLE_BTN_RESET = pygame.Rect(W // 2 - 140, 420, 280, 60)
TITLE_BTN_QUIT = pygame.Rect(W // 2 - 140, 490, 280, 60)


def draw_title_button(surf, rect, text, primary=False):
    fill = (40, 22, 8) if primary else (14, 20, 28)
    border = ACCENT if primary else BORDER
    rounded_rect(surf, rect, fill, 10)
    rounded_rect(surf, rect, border, 10, width=2 if primary else 1)
    col = ACCENT if primary else TEXT
    draw_text(surf, text, rect.center, F_MD, col, anchor="center")


def draw_title(surf, t):
    surf.blit(get_title_bg(), (0, 0))
    draw_text(surf, "КЛИНКЕР", (W // 2, 130), F_HUGE, (255, 255, 255), anchor="center")
    draw_text(surf, "РАКЕТА НА ЛАДОНИ", (W // 2, 190), F_MD, ACCENT, anchor="center")
    draw_text(surf, "«Степь помнит. Ракета не ждёт».", (W // 2, 240), F_SM, MUTED, anchor="center")
    draw_rocket(surf, W // 2, 295, 40)
    draw_title_button(surf, TITLE_BTN_PLAY, "ИГРАТЬ", primary=True)
    draw_title_button(surf, TITLE_BTN_RESET, "СБРОСИТЬ ПРОГРЕСС")
    draw_title_button(surf, TITLE_BTN_QUIT, "ВЫХОД")
    draw_text(surf, "v3.2 · СТЕПЬ · 2026 · мышь + Space", (W // 2, H - 30), F_XS, MUTED, anchor="center")


def main():
    global G
    loaded = load_game()
    if loaded:
        G = loaded
    G["last_tick"] = pygame.time.get_ticks() / 1000.0
    clickables = []
    running = True
    last_save = 0.0

    while running:
        dt_ms = clock.tick(FPS)
        dt = dt_ms / 1000.0
        t = pygame.time.get_ticks() / 1000.0

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                save_game(G)
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE or (IS_ANDROID and e.key == pygame.K_AC_BACK):
                    if G["screen"] == "title":
                        save_game(G)
                        running = False
                    else:
                        save_game(G)
                        G["screen"] = "title"
                elif e.key == pygame.K_F5:
                    save_game(G)
                    add_toast(G, "Сохранено")
                elif e.key == pygame.K_SPACE and G["screen"] == "game":
                    if G["heat"] >= 100:
                        add_toast(G, "Перегрев!")
                    else:
                        gain = G["click_power"]
                        G["traction"] += gain
                        G["clicks"] += 1
                        G["heat"] = min(G["heat_max"], G["heat"] + 6 * G["heat_mult"])
                        spawn_burst(G, 580, 340, 10, ACCENT)
                        add_float(G, 580, 320, f"+{fmt(gain)}")
                        G["first_click_done"] = True
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                mx, my = e.pos
                if G["screen"] == "title":
                    if TITLE_BTN_PLAY.collidepoint(mx, my):
                        G["screen"] = "game"
                        G["last_tick"] = pygame.time.get_ticks() / 1000.0
                        add_toast(G, "Смена началась!")
                    elif TITLE_BTN_RESET.collidepoint(mx, my):
                        reset_save()
                        G = new_state()
                        G["screen"] = "title"
                        add_toast(G, "Сохранение сброшено")
                    elif TITLE_BTN_QUIT.collidepoint(mx, my):
                        save_game(G)
                        running = False
                else:
                    handled = False
                    for rect, cb in clickables:
                        if rect.collidepoint(mx, my):
                            cb()
                            handled = True
                            break
                    if not handled:
                        handle_click(G, mx, my)

        now = pygame.time.get_ticks() / 1000.0
        if G["screen"] == "game":
            dt_real = min(1.0, now - G["last_tick"])
            G["last_tick"] = now
            G["traction"] += G["per_sec"] * dt_real
            if G["heat"] > 0:
                G["heat"] = max(0, G["heat"] - 3 * dt_real)
            if G["active_contract"]:
                G["contract_time_left"] -= dt_real
                if G["contract_time_left"] <= 0:
                    c = G["active_contract"]
                    if G["traction"] >= c["need"]:
                        G["traction"] -= c["need"]
                        G["telemetry"] += c["reward"]
                        c["done"] = True
                        add_toast(G, f"Контракт выполнен! +{c['reward']} телеметрии")
                        set_speech(G, "Контракт закрыт. Хорошая работа.")
                    else:
                        add_toast(G, f"Контракт провален: {c['name']}")
                        G["traction"] = max(0, G["traction"] * 0.9)
                    c["active"] = False
                    G["active_contract"] = None
            if G["event_cooldown"] > 0:
                G["event_cooldown"] -= dt_real
            update_particles(G)
            update_floats(G, dt_real)
            check_achievements(G)
            if now - last_save > 5:
                save_game(G)
                last_save = now
        update_toasts(G, dt)

        screen.fill(BG)
        draw_stars(screen, t)
        clickables = []

        if G["screen"] == "title":
            draw_title(screen, t)
            draw_toasts(screen, G)
        else:
            draw_topbar(screen, G)
            draw_left_panel(screen, G)
            draw_clicker(screen, G, 580, 340, 140)
            draw_launch_button(screen, G, 580, 620)
            draw_text(screen, G["ticker"], (580, 680), F_SM, MUTED, anchor="center")
            draw_particles(screen, G)
            draw_floats(screen, G)
            clickables = draw_right_panel(screen, G)
            if G["event_modal"]:
                clickables = draw_event_modal(screen, G)
            draw_toasts(screen, G)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
