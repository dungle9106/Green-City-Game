"""Hỗ trợ tiếp cận: chế độ màu cho người mù màu đỏ–lục (loại phổ biến nhất).

Khi bật, các màu "xanh lá = tốt" đổi sang xanh dương và "đỏ = xấu" đổi sang cam, nên hai trạng thái
vẫn phân biệt được bằng cả màu lẫn độ sáng. Chỉ áp dụng cho chữ, thanh chỉ số và lớp bản đồ;
hình vẽ thành phố giữ nguyên.
"""

colorblind = False
_cache = {}


def set_colorblind(on):
    global colorblind
    colorblind = bool(on)
    _cache.clear()


def cb(col):
    """Đổi màu theo chế độ mù màu (giữ nguyên kênh alpha nếu có)."""
    if not colorblind:
        return col
    key = tuple(col)
    out = _cache.get(key)
    if out is None:
        r, g, b = key[:3]
        if g > r + 60 and g >= b:                     # xanh lá đậm (báo "tốt") → xanh dương
            out = (int(r * 0.55), int(g * 0.72), min(255, int(g * 1.02) + 25))
        elif r > g + 50 and r > b + 30:               # đỏ → cam sáng
            out = (r, min(255, int(r * 0.6 + g * 0.25)), int(b * 0.35))
        else:
            out = (r, g, b)
        out = out + key[3:]
        if len(_cache) > 4000:
            _cache.clear()
        _cache[key] = out
    return out
