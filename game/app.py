"""Giữ tương thích: các màn hình nay nằm trong gói game/scenes/, vòng lặp game ở game/engine.py.

  game/engine.py          Game (vòng lặp, chuyển màn hình, tự lưu), TouchInput (cảm ứng)
  game/scenes/base.py     Scene, title_banner, sound_buttons, BackdropCity, today_key
  game/scenes/menus.py    Menu chính, chọn màn, nâng cấp sao, thành tựu, bảng xếp hạng, hướng dẫn
  game/scenes/modes.py    Tự do, Thử thách ngày, Thử thách trùm, Kịch bản giáo dục, Hành trình ngẫu nhiên
  game/scenes/editor.py   Trình tạo màn, danh sách màn tự tạo
  game/scenes/social.py   Bảng xếp hạng nhiều tab, chia sẻ & phát lại, xem lại ván
  game/scenes/play.py     Màn chơi chính
  game/scenes/summary.py  Màn tổng kết
  game/scenes/settings.py Cài đặt

Code cũ viết `from game.app import Game, PlayScene` vẫn chạy được nhờ các dòng nhập lại dưới đây.
"""
from . import achievements as ACH, perks as PERKS, storage, audio, i18n, access  # noqa: F401
from .engine import Game, TouchInput  # noqa: F401
from .scenes.base import Scene, title_banner, sound_buttons, BackdropCity, today_key  # noqa: F401
from .scenes.settings import SettingsScene  # noqa: F401
from .scenes.menus import (MenuScene, LevelSelectScene, UpgradeScene, AchievementScene,  # noqa: F401
                           LeaderboardScene, HelpScene)
from .scenes.modes import SandboxScene, DailyScene, BossScene, ScenarioScene, RunScene  # noqa: F401
from .scenes.editor import EditorScene, CustomScene  # noqa: F401
from .scenes.social import ShareScene, ReplayScene  # noqa: F401
from .scenes.play import PlayScene  # noqa: F401
from .scenes.summary import SummaryScene  # noqa: F401
