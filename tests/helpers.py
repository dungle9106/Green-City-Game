"""Tiện ích dùng chung cho các bài kiểm thử (không phụ thuộc pytest)."""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from game.config import load_balance  # noqa: E402
from game.levels import LEVELS  # noqa: E402
from game.city import City  # noqa: E402
from game.bots import BalancedBot, _renew  # noqa: E402

BAL = load_balance()

from game import storage as _storage  # noqa: E402
# Hàm lưu/nạp thật, cất lại trước khi các bài kiểm thử thay storage.save bằng hàm rỗng (để không ghi save_data.json)
REAL_SAVE, REAL_LOAD = _storage.save, _storage.load


def new_city(level_no=20, turns=0, seed_bot=0, level=None):
    """Thành phố của màn level_no, cho bot "giỏi" chơi trước `turns` lượt."""
    c = City(BAL, level or LEVELS[level_no - 1])
    bot = BalancedBot(seed_bot)
    for _ in range(turns):
        _renew(c)
        bot.act(c)
        c.step()
    c.finished = None
    return c


def rich(c, money=50000, mat=500, leaf=300):
    c.money += money
    c.mat += mat
    c.leaf += leaf
    return c


def snapshot(c):
    """Các chỉ số chính, để so sánh trạng thái trước/sau."""
    return (round(c.money, 3), round(c.mat, 3), round(c.leaf, 3), len(c.grid), round(c.net_income, 4), c.eco,
            round(c.supply, 3), round(c.demand, 3), round(c.water_supply, 3), round(c.congestion, 5),
            len(c.decisions), len(c.owned))
