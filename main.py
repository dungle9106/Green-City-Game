"""GREEN CITY – Nhóm 10. Điểm vào game (chạy được cả trên máy tính lẫn web qua pygbag).

    python main.py            # chơi
    pygbag .                  # build bản WebAssembly, mở http://localhost:8000
"""
import asyncio
import os
import sys

import pygame

from game.config import FPS
from game.app import Game
from game.display import Stage, enable_hidpi
from game import audio, storage


def fit_web_canvas():
    """Bản web: căn lại khung game theo tỉ lệ 16:9 sau khi đã tạo cửa sổ 1280×720.

    pygbag tự gọi window_resize() khi vừa chạy main.py, đọc tỉ lệ canvas sau 100 ms.
    Máy chậm thì lúc đó canvas vẫn là 1×1 → khung bị kéo thành hình vuông, chữ méo.
    """
    if sys.platform != "emscripten":
        return
    try:
        import platform as pf
        pf.window.window_resize()
    except Exception:
        pass


async def main():
    enable_hidpi()
    audio.pre_init()
    pygame.init()
    # độ nét chọn trong Cài đặt (biến môi trường GREENCITY_SCALE vẫn được ưu tiên; bản web luôn dùng 1x)
    scale = None
    if sys.platform != "emscripten" and not os.environ.get("GREENCITY_SCALE"):
        scale = storage.load().get("scale")
    stage = Stage(scale)
    pygame.display.set_caption("Green City – Nhóm 10")
    fit_web_canvas()
    clock = pygame.time.Clock()
    game = Game(stage)
    while game.running:
        dt = min(clock.tick(FPS) / 1000.0, 0.1)
        game.frame(dt)
        pygame.display.flip()
        await asyncio.sleep(0)  # bắt buộc cho pygbag (trình duyệt)
    pygame.quit()
    if sys.platform != "emscripten":
        sys.exit()


asyncio.run(main())
