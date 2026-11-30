"""Âm thanh tổng hợp hoàn toàn bằng code: hiệu ứng và một bản nhạc nền tự sáng tác.

Không dùng file âm thanh nên không vướng bản quyền. Nếu máy không có thiết bị âm thanh,
mọi hàm ở đây tự bỏ qua và game vẫn chạy bình thường.
"""
import math
import random
import sys
import threading
import time
from array import array

import pygame

RATE = 22050
MUSIC_CH = 0
_ready = False
_sounds = {}
_music = None
music_on = True
sfx_on = True
MUSIC_VOLUME = 0.3
music_vol = 1.0     # âm lượng người chơi chọn (0–1), nhân với mức gốc
sfx_vol = 1.0


def pre_init():
    """Gọi trước pygame.init() để mixer mở đúng định dạng đơn kênh 16 bit."""
    try:
        pygame.mixer.pre_init(RATE, -16, 1, 512, allowedchanges=0)
    except (TypeError, pygame.error):
        pygame.mixer.pre_init(RATE, -16, 1, 512)


def _silent(d):
    return array("f", bytes(4 * max(1, int(RATE * d))))


def tone(f, d, a=0.5, attack=0.004, decay=6.0, wave="sine", slide=0.0):
    """Một nốt: tần số f (có thể trượt), dài d giây, tắt dần theo hàm mũ."""
    n = max(1, int(RATE * d))
    out = array("f", bytes(4 * n))
    phase = 0.0
    tau = math.tau
    sin = math.sin
    for i in range(n):
        t = i / RATE
        phase += (f + slide * t) / RATE
        if wave == "sine":
            v = sin(tau * phase)
        elif wave == "soft":       # có thêm bồi âm, nghe như đàn gảy
            v = sin(tau * phase) + 0.32 * sin(2 * tau * phase) * math.exp(-t * 7) + 0.12 * sin(3 * tau * phase) * math.exp(-t * 11)
        elif wave == "square":
            v = 0.6 if phase % 1 < 0.5 else -0.6
        else:                      # tam giác
            v = 2 * abs(2 * (phase % 1) - 1) - 1
        env = min(1.0, t / attack) * math.exp(-t * decay)
        out[i] = v * env * a
    return out


def noise(d, a=0.5, decay=10.0, smooth=0.3, seed=1):
    """Tiếng ồn đã làm mượt; smooth càng nhỏ tiếng càng trầm."""
    r = random.Random(seed)
    n = max(1, int(RATE * d))
    out = array("f", bytes(4 * n))
    y = 0.0
    for i in range(n):
        y += (r.uniform(-1, 1) - y) * smooth
        out[i] = y * a * math.exp(-i / RATE * decay)
    return out


def layer(buf, src, at=0.0, wrap=False):
    start = int(at * RATE)
    n = len(buf)
    if wrap:
        for i, v in enumerate(src):
            buf[(start + i) % n] += v
    else:
        for i, v in enumerate(src):
            if start + i >= n:
                break
            buf[start + i] += v
    return buf


def to_sound(buf, peak=0.85):
    top = max(max(buf), -min(buf), 1e-6)
    k = 32767 * peak / top
    return pygame.mixer.Sound(buffer=array("h", (int(v * k) for v in buf)).tobytes())


def _note(semi):
    return 261.63 * 2 ** (semi / 12)     # semi tính từ nốt Đô giữa


def _arpeggio(steps, gap, length, a=0.5, wave="soft", decay=5.0):
    buf = _silent(length)
    for i, semi in enumerate(steps):
        layer(buf, tone(_note(semi), max(0.25, length - i * gap), a, decay=decay, wave=wave), i * gap)
    return buf


def _synth_effects():
    s = {}
    s["click"] = layer(tone(880, 0.05, 0.5, decay=70, wave="tri"), noise(0.02, 0.15, 150, 0.6))
    s["error"] = layer(tone(196, 0.2, 0.5, decay=9, wave="tri", slide=-90), tone(185, 0.2, 0.35, decay=9, wave="tri", slide=-90))
    thud = layer(tone(120, 0.24, 0.8, decay=16, slide=-180), noise(0.2, 0.55, 22, 0.16, 2))
    s["place"] = layer(_silent(0.3), thud)
    s["hammer"] = layer(tone(1300, 0.06, 0.32, decay=60, wave="tri"), noise(0.05, 0.42, 70, 0.5, 3))
    s["done"] = _arpeggio([12, 16, 19, 24], 0.085, 0.7, 0.45, decay=5)
    s["coin"] = layer(layer(_silent(0.28), tone(1319, 0.1, 0.4, decay=26, wave="tri")), tone(1760, 0.2, 0.45, decay=14, wave="tri"), 0.06)
    s["leaf"] = _arpeggio([19, 24, 28], 0.06, 0.45, 0.4, "sine", 8)
    s["upgrade"] = _arpeggio([7, 12, 16, 19, 24, 28], 0.07, 0.85, 0.42, decay=4.5)
    boom = layer(noise(0.65, 0.9, 6, 0.1, 5), tone(70, 0.5, 0.8, decay=7, slide=-40))
    for i, at in enumerate((0.04, 0.13, 0.25, 0.36)):
        layer(boom, noise(0.1, 0.5, 34, 0.45, 6 + i), at)
    s["demolish"] = boom
    s["policy"] = _arpeggio([7, 12], 0.09, 0.32, 0.45, "tri", 9)
    s["good"] = _arpeggio([12, 16, 19], 0.1, 0.55, 0.4, decay=5)
    alarm = _silent(0.62)
    for i in range(3):
        layer(alarm, tone(622, 0.18, 0.34, decay=4, wave="square"), i * 0.2)
    s["event"] = alarm
    s["achieve"] = _arpeggio([12, 19, 24, 31], 0.1, 0.9, 0.42, decay=4)
    s["star"] = layer(tone(1568, 0.3, 0.45, decay=11, wave="tri"), tone(2349, 0.26, 0.2, decay=13))
    s["win"] = _arpeggio([0, 4, 7, 12, 16, 19, 24, 28], 0.11, 1.7, 0.4, decay=2.6)
    lose = _silent(1.5)
    for i, semi in enumerate((7, 3, 0, -5)):
        layer(lose, tone(_note(semi), 1.0, 0.42, decay=3, wave="soft"), i * 0.25)
    s["lose"] = lose
    bird = _silent(0.5)
    for i in range(3):
        layer(bird, tone(3100, 0.1, 0.3, 0.008, 14, "sine", slide=-7000 if i % 2 else 8000), i * 0.14)
    s["bird"] = bird
    return s


def _synth_music():
    """Bản nhạc nền nhẹ nhàng 16 ô nhịp, nối vòng liền mạch. Trả về mảng mẫu âm."""
    bpm = 84
    beat = 60 / bpm
    bars = 16
    length = bars * 4 * beat
    buf = _silent(length)
    r = random.Random(2026)
    # (âm gốc, các nốt trong hợp âm) tính theo nửa cung từ nốt Đô giữa
    progression = [(-12, (0, 4, 7)), (-15, (-3, 0, 4)), (-7, (5, 9, 12)), (-5, (7, 11, 14)),
                   (-12, (0, 4, 7)), (-8, (4, 7, 11)), (-7, (5, 9, 12)), (-5, (7, 11, 14))]
    pent = [0, 2, 4, 7, 9, 12, 14, 16, 19]
    plucks = {}

    def pluck(semi, d, a, decay):
        key = (semi, d, a, decay)
        if key not in plucks:
            plucks[key] = tone(_note(semi), d, a, 0.006, decay, "soft")
        return plucks[key]

    idx = 4
    for bar in range(bars):
        root, chord = progression[bar % 8]
        t0 = bar * 4 * beat
        layer(buf, pluck(root, beat * 3.6, 0.3, 1.2), t0, wrap=True)
        layer(buf, pluck(root + 7, beat * 1.6, 0.14, 2.0), t0 + beat * 2, wrap=True)
        pattern = (0, 1, 2, 1, 2, 1, 2, 1) if bar % 2 == 0 else (0, 2, 1, 2, 0, 2, 1, 2)
        for i, k in enumerate(pattern):
            semi = chord[k] + (12 if k == 2 and i % 4 == 3 else 0)
            layer(buf, pluck(semi, beat * 1.7, 0.13, 3.0), t0 + i * beat / 2, wrap=True)
        time.sleep(0.002)              # nhường CPU để game không khựng khi đang dựng nhạc
        if bar % 4 != 3:
            t = 0.0
            while t < 3.5:
                idx = max(0, min(len(pent) - 1, idx + r.choice((-2, -1, -1, 1, 1, 2))))
                semi = pent[idx] + 12
                d = r.choice((1.0, 1.0, 1.5, 2.0))
                layer(buf, pluck(semi, beat * 2.2, 0.16, 2.2), t0 + t * beat, wrap=True)
                t += d
    return buf


def _loopify(buf, fade=0.4):
    """Trộn đuôi vào đầu để vòng lặp nối liền, không có tiếng tách."""
    n, f = len(buf), int(RATE * fade)
    out = array("f", buf[:n - f])
    for i in range(f):
        t = i / f
        out[i] = buf[i] * t + buf[n - f + i] * (1 - t)
    return out


def _synth_ambient():
    """Âm thanh nền của thành phố: chim, dế đêm, sóng biển, mưa, xe cộ. Mỗi loại một vòng lặp vài giây."""
    r = random.Random(77)
    amb = {}
    # chim hót: vài tiếng ríu rít ngẫu nhiên trong 9 giây
    birds = _silent(9.4)
    for _ in range(11):
        at = r.uniform(0, 8.6)
        f0 = r.uniform(2600, 4200)
        for k in range(r.randint(2, 4)):
            layer(birds, tone(f0 * r.uniform(0.9, 1.15), 0.09, 0.22, 0.006, 16, "sine", slide=r.choice((-5000, 6000))),
                  at + k * 0.12)
    amb["birds"] = _loopify(birds)
    # dế kêu: từng đợt xung nhanh ở tần số cao
    night = _silent(6.4)
    for _ in range(14):
        at, f0 = r.uniform(0, 5.8), r.uniform(4200, 5200)
        for k in range(r.randint(4, 9)):
            layer(night, tone(f0, 0.025, 0.12, 0.003, 40, "sine"), at + k * 0.035)
    amb["night"] = _loopify(night)
    # sóng biển: tiếng ồn trầm, mạnh lên rồi lắng xuống theo nhịp ~5 giây
    waves = noise(10.4, 1.0, 0.0, 0.05, 11)
    for i in range(len(waves)):
        t = i / RATE
        waves[i] *= 0.15 + 0.6 * math.sin(math.pi * ((t / 5.2) % 1.0)) ** 2
    amb["waves"] = _loopify(waves, 1.0)
    # mưa: tiếng rào rào sáng + vài giọt lách tách
    rain = noise(6.4, 0.5, 0.0, 0.55, 12)
    for _ in range(60):
        layer(rain, noise(0.02, 0.5, 120, 0.8, r.randint(1, 999)), r.uniform(0, 6.2))
    amb["rain"] = _loopify(rain)
    # xe cộ: tiếng ù trầm của thành phố + động cơ chạy qua
    traffic = noise(8.4, 0.6, 0.0, 0.025, 13)
    for _ in range(6):
        layer(traffic, tone(r.uniform(70, 120), 1.6, 0.18, 0.5, 1.2, "tri", slide=r.uniform(-30, 30)), r.uniform(0, 6.6))
    amb["traffic"] = _loopify(traffic)
    return amb


# kênh dành riêng: 0 nhạc nền, 1–5 âm thanh môi trường
AMBIENT = ("birds", "night", "waves", "rain", "traffic")
AMB_GAIN = {"birds": 0.35, "night": 0.3, "waves": 0.45, "rain": 0.5, "traffic": 0.3}
_ambient = {}
_amb_level = {k: 0.0 for k in AMBIENT}


def _build_music():
    global _music
    try:
        _music = to_sound(_synth_music(), 0.8)
        _apply_music()
    except pygame.error:
        _music = None
    # Chạy ở luồng nền: dựng đủ mọi loại âm thanh rồi mới gán một lần. Nếu nạp dần vào _ambient,
    # ambient() ở luồng chính có thể thấy dict "không rỗng" mà thiếu một loại → KeyError, game văng.
    try:
        built = {k: to_sound(buf, 0.7) for k, buf in _synth_ambient().items()}
    except pygame.error:
        built = {}
    if all(k in built for k in AMBIENT):
        _ambient.update(built)


def ambient(targets, dt=0.016):
    """Đặt mức âm thanh môi trường (0–1 cho từng loại), chuyển mượt. Gọi mỗi khung hình;
    targets rỗng = im lặng (ở menu)."""
    if not _ready or not _ambient:
        return
    for i, k in enumerate(AMBIENT):
        want = targets.get(k, 0.0) if sfx_on else 0.0
        cur = _amb_level[k]
        cur += (want - cur) * min(1.0, dt * 1.5)
        _amb_level[k] = cur
        ch = pygame.mixer.Channel(1 + i)
        vol = cur * AMB_GAIN[k] * sfx_vol
        if vol > 0.005:
            if not ch.get_busy():
                ch.play(_ambient[k], loops=-1, fade_ms=800)
            ch.set_volume(vol)
        elif ch.get_busy() and cur < 0.003:
            ch.stop()


def _apply_music():
    if not _ready or _music is None:
        return
    ch = pygame.mixer.Channel(MUSIC_CH)
    if music_on and music_vol > 0:
        ch.set_volume(MUSIC_VOLUME * music_vol)
        if not ch.get_busy():
            ch.play(_music, loops=-1, fade_ms=1500)
    else:
        ch.stop()


def init(profile=None):
    """Tạo hiệu ứng ngay, còn nhạc nền dựng ở luồng phụ để không làm chậm lúc mở game."""
    global _ready, _sounds, music_on, sfx_on, music_vol, sfx_vol
    if profile:
        cfg = profile.get("audio", {})
        music_on, sfx_on = cfg.get("music", True), cfg.get("sfx", True)
        music_vol, sfx_vol = cfg.get("music_vol", 1.0), cfg.get("sfx_vol", 1.0)
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(RATE, -16, 1, 512)
        pygame.mixer.set_num_channels(20)
        pygame.mixer.set_reserved(6)          # 0: nhạc nền, 1–5: âm thanh môi trường
        _sounds = {k: to_sound(v) for k, v in _synth_effects().items()}
    except pygame.error as e:
        print("Không mở được thiết bị âm thanh, game chạy không tiếng:", e)
        return
    for k, v in (("hammer", 0.3), ("bird", 0.16), ("click", 0.55), ("place", 0.7)):
        _sounds[k].set_volume(v)
    _ready = True
    if sys.platform != "emscripten":
        threading.Thread(target=_build_music, daemon=True).start()


def play(name):
    if _ready and sfx_on and sfx_vol > 0:
        ch = _sounds[name].play()
        if ch is not None:
            ch.set_volume(sfx_vol)


def set_volume(profile, kind, v):
    """Đặt âm lượng nhạc nền ("music") hoặc hiệu ứng ("sfx"), v trong khoảng 0–1."""
    global music_vol, sfx_vol
    v = max(0.0, min(1.0, round(v, 2)))
    if kind == "music":
        music_vol = v
        _apply_music()
    else:
        sfx_vol = v
    _remember(profile)


def toggle_music(profile):
    global music_on
    music_on = not music_on
    _remember(profile)
    _apply_music()


def toggle_sfx(profile):
    global sfx_on
    sfx_on = not sfx_on
    _remember(profile)


def _remember(profile):
    profile["audio"] = {"music": music_on, "sfx": sfx_on, "music_vol": music_vol, "sfx_vol": sfx_vol}
