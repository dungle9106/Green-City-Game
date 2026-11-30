"""Cấu hình chung: kích thước màn hình, màu sắc, nạp file tham số cân bằng (Task 4)."""
import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

SCREEN_W, SCREEN_H = 1280, 720
FPS = 60
TILE_W, TILE_H = 96, 48   # kích thước ô ở zoom 1, tính theo hệ 1280×720

# Số ô công trình chiếm (theo trục x, trục y). Mặc định 1×1; mỗi khối đất giữa các đường rộng 2×2.
FOOTPRINTS = {"office": (1, 2), "park": (2, 1), "recycle": (2, 1), "windplant": (2, 1), "mall": (2, 2),
              "forest": (2, 2), "solar": (2, 2), "coal": (2, 2), "factory": (2, 2), "school": (2, 1),
              "water_plant": (2, 1), "metro": (2, 1), "hospital": (2, 1),
              "eco_village": (2, 2), "pond": (2, 2), "tech_park": (2, 2), "hydro": (2, 1), "biomass": (2, 1),
              "incinerator": (2, 1), "textile": (2, 1), "farmers_market": (2, 1), "hotel": (1, 2)}

# Nhóm công trình (khớp ma trận tòa nhà – Task 2)
CATEGORIES = [
    ("res", "Dân cư"),
    ("com", "Thương mại"),
    ("eco", "Sinh thái"),
    ("pow", "Năng lượng"),
    ("ind", "Công nghiệp"),
    ("srv", "Vật liệu & rác"),
    ("inf", "Hạ tầng: nước & giao thông"),
    ("pub", "Dịch vụ công: cứu hỏa, an ninh, y tế"),
]

COL = {
    "grass": (120, 186, 72), "grass2": (112, 178, 66), "grass_edge": (88, 150, 52),
    "road": (128, 132, 138), "road_dark": (104, 108, 114), "sidewalk": (206, 206, 196),
    "line": (245, 245, 235), "ui_bg": (34, 52, 40), "ui_panel": (238, 242, 232),
    "ui_card": (250, 250, 246), "ui_border": (150, 165, 150), "text": (34, 40, 36),
    "white": (255, 255, 255), "green": (64, 170, 70), "green_d": (40, 120, 50),
    "red": (214, 60, 52), "yellow": (250, 206, 60), "blue": (60, 140, 220),
    "orange": (240, 150, 50), "gray": (150, 150, 150), "dark": (30, 34, 32),
}


def load_balance(path=None):
    path = path or os.path.join(DATA_DIR, "balance.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)
