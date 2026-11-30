"""Lớp bản đồ (overlay): tô màu từng ô theo một chỉ số để người chơi thấy "vì sao" trước khi quyết định.

  env     – môi trường lân cận: tổng hiệu ứng lan tỏa (cây xanh +, nhà máy/than −) tại ô đó
  value   – giá đất: hệ số tiền thuê một ngôi nhà xây ở ô đó sẽ nhận
  transit – phủ sóng xe buýt (bán kính 2) và tàu điện ngầm (bán kính 3)
  status  – tình trạng từng công trình: tốt, xuống cấp, bỏ hoang/hỏng, có dân đang yêu cầu
  service – nhà ở có đủ cứu hỏa, an ninh, y tế hay còn thiếu dịch vụ nào
  noise   – tiếng ồn tại từng ô (nhà máy, nhiệt điện, TT thương mại… ồn; cây xanh làm dịu)

Chỉ tính toán (không phụ thuộc Pygame); renderer tô màu, PlayScene vẽ chú thích và giá trị khi rê chuột.
"""
from .city import rect_gap

LAYERS = [
    ("env", "Môi trường lân cận"),
    ("value", "Giá đất (hệ số tiền thuê)"),
    ("transit", "Phủ sóng xe buýt & tàu điện"),
    ("status", "Tình trạng công trình"),
    ("service", "Dịch vụ công: cứu hỏa, an ninh, y tế"),
    ("noise", "Tiếng ồn"),
]
NAMES = dict(LAYERS)
TRANSIT_R = {"bus_stop": 2, "metro": 3, "bike_station": 1}

# chú thích: danh sách (màu, nhãn)
LEGEND = {
    "env": [((214, 60, 52), "Ô nhiễm ≤ −20: nhà bị bỏ hoang"), ((240, 170, 80), "Hơi ô nhiễm"),
            ((236, 236, 220), "Trung tính"), ((90, 190, 80), "Trong lành")],
    "value": [((214, 80, 60), "Thấp (< 0,8)"), ((240, 210, 90), "Bình thường (1,0)"), ((70, 180, 90), "Cao (≥ 1,3)")],
    "transit": [((60, 140, 230), "Có xe buýt/tàu điện"), ((240, 150, 60), "Nhà ở chưa có")],
    "status": [((70, 180, 90), "Hoạt động tốt"), ((240, 160, 50), "Xuống cấp"), ((200, 50, 45), "Bỏ hoang / hỏng"),
               ((70, 130, 220), "Dân đang yêu cầu")],
    "service": [((70, 180, 90), "Đủ dịch vụ đang cần"), ((240, 170, 60), "Thiếu 1 dịch vụ"),
                ((210, 60, 50), "Thiếu từ 2 dịch vụ"), ((120, 160, 230), "Vùng phủ của trạm (ô trống)")],
    "noise": [((236, 236, 220), "Yên tĩnh"), ((240, 190, 90), "Hơi ồn (2–4)"), ((214, 70, 60), "Rất ồn (≥ 5)"),
              ((90, 190, 120), "Được cây xanh làm dịu")],
}


def _mix(a, b, t):
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _auras(city):
    out = []
    pol = city.policies
    for b in city.grid.values():
        a = city.B[b.kind].get("aura")
        if not a:
            continue
        eco = a["eco"]
        if city.B[b.kind]["cat"] == "ind" and pol.is_active("pause_factory"):
            eco = 0
        elif eco < 0 and pol.is_active("carbon_tax"):
            eco *= 0.7
        out.append((b, eco, a["rent"], a["radius"]))
    return out


def tile_env_rent(city, x, y, auras=None):
    """(môi trường lân cận, hệ số tiền thuê) của một ô trống, giống cách City.recompute tính cho nhà 1×1."""
    eco, rent = 0.0, 1.0
    for b, e, r, rad in (auras if auras is not None else _auras(city)):
        if rect_gap(x, y, 1, 1, b.x, b.y, b.w, b.h) <= rad:
            eco += e
            rent += r
    if eco < 0:
        rent *= max(0.0, 1 + eco / 40.0)
    return eco, rent


def _covered(city):
    cov = set()
    stops = [b for b in city.grid.values() if b.kind in TRANSIT_R and not b.abandoned]
    if not stops:
        return cov
    for x in range(city.size):
        for y in range(city.size):
            if any(rect_gap(x, y, 1, 1, s.x, s.y, s.w, s.h) <= TRANSIT_R[s.kind] for s in stops):
                cov.add((x, y))
    return cov


def compute(city, mode):
    """{ô: (r, g, b, alpha)} cho các ô cần tô."""
    out = {}
    tiles = [t for t in city.owned if t not in city.roads]
    if mode in ("env", "value"):
        auras = _auras(city)
        for t in tiles:
            b = city.occ.get(t)
            if b is not None:
                eco, rent = b.local_eco, b.rent_mult
                if city.B[b.kind]["cat"] not in ("res", "com") and mode == "value":
                    continue
            else:
                eco, rent = tile_env_rent(city, t[0], t[1], auras)
            if mode == "env":
                if eco < 0:
                    col = _mix((240, 170, 80), (214, 60, 52), -eco / 20.0)
                    out[t] = col + (int(130 + min(100, -eco * 5)),)
                elif eco > 0:
                    out[t] = _mix((200, 230, 170), (60, 180, 70), eco / 15.0) + (int(110 + min(90, eco * 6)),)
            else:
                col = _mix((214, 80, 60), (240, 210, 90), (rent - 0.6) / 0.4) if rent < 1.0 else \
                    _mix((240, 210, 90), (70, 180, 90), (rent - 1.0) / 0.3)
                out[t] = col + (165,)
    elif mode == "transit":
        cov = _covered(city)
        for t in tiles:
            b = city.occ.get(t)
            if t in cov:
                out[t] = (60, 140, 230, 150)
            elif b is not None and city.B[b.kind]["cat"] == "res" and city.B[b.kind]["pop"] > 0:
                out[t] = (240, 150, 60, 170)
    elif mode in ("service", "noise"):
        out = compute_extra(city, mode, tiles)
    elif mode == "status":
        for t in tiles:
            b = city.occ.get(t)
            if b is None:
                continue
            if city.is_broken(b) or b.abandoned:
                col = (200, 50, 45)
            elif city.requests.of(b):
                col = (70, 130, 220)
            elif city.is_worn(b):
                col = (240, 160, 50)
            else:
                col = (70, 180, 90)
            out[t] = col + (170,)
    return out


def _svc_missing(city, b):
    """Các dịch vụ thành phố đang cần mà nhà b chưa được phủ."""
    from .society import SERVICES, SVC_BIT, SERVICE_NAMES
    soc = city.society
    return [SERVICE_NAMES[k] for k in SERVICES if soc.S.get(k) and soc.need[k] > 0 and not b.svc & SVC_BIT[k]]


def _tile_noise(city, x, y):
    """Tiếng ồn tại ô trống (x, y), tính như cho một ngôi nhà 1×1 đặt ở đó."""
    soc = city.society
    if not soc.N:
        return 0.0
    v = 0.0
    for s in city.grid.values():
        n = city.B[s.kind].get("noise")
        if n and not s.abandoned and rect_gap(x, y, 1, 1, s.x, s.y, s.w, s.h) <= n["radius"]:
            if not (city.B[s.kind]["cat"] == "ind" and city.policies.is_active("pause_factory")):
                v += n["v"]
    return v + soc.N["jam"] * city.jam


def compute_extra(city, mode, tiles):
    out = {}
    if mode == "service":
        soc = city.society
        stations = [(s, soc.svc_radius(s.kind)) for s in city.grid.values() if soc.svc_radius(s.kind)]
        for t in tiles:
            b = city.occ.get(t)
            if b is not None and city.B[b.kind]["cat"] == "res" and city.B[b.kind]["pop"] > 0:
                miss = len(_svc_missing(city, b))
                out[t] = ((70, 180, 90) if not miss else (240, 170, 60) if miss == 1 else (210, 60, 50)) + (175,)
            elif b is None and any(rect_gap(t[0], t[1], 1, 1, s.x, s.y, s.w, s.h) <= r for s, r in stations):
                out[t] = (120, 160, 230, 90)
    elif mode == "noise":
        for t in tiles:
            b = city.occ.get(t)
            v = city.society.noise_at(city, b) if b is not None else _tile_noise(city, *t)
            if b is not None and b.noise < 0 and v <= 0:
                out[t] = (90, 190, 120, 140)
            elif v >= 1:
                out[t] = _mix((240, 210, 120), (214, 70, 60), (v - 1) / 4.0) + (int(110 + min(110, v * 20)),)
    return out


def describe(city, mode, t):
    """Dòng chữ khi rê chuột lên ô t."""
    if t not in city.owned or t in city.roads:
        return ""
    b = city.occ.get(t)
    name = city.B[b.kind]["name"] if b else "Ô trống"
    if mode in ("env", "value"):
        eco, rent = (b.local_eco, b.rent_mult) if b else tile_env_rent(city, *t)
        extra = " – nhà ở đây sẽ bị bỏ hoang!" if eco <= city.ENV["abandon_local_eco"] else ""
        return "%s: môi trường lân cận %+d, hệ số tiền thuê x%.2f%s" % (name, eco, rent, extra)
    if mode == "transit":
        return "%s: %s" % (name, "có xe buýt/tàu điện trong tầm đi bộ" if t in _covered(city)
                           else "chưa có trạm trong bán kính 2 ô (tàu điện: 3 ô)")
    if mode == "service":
        if b and city.B[b.kind]["cat"] == "res" and city.B[b.kind]["pop"] > 0:
            miss = _svc_missing(city, b)
            return "%s: %s" % (name, ("thiếu " + ", ".join(m.lower() for m in miss)) if miss else "đủ dịch vụ đang cần")
        r = city.society.svc_radius(b.kind) if b else 0
        return "%s%s" % (name, ": phủ sóng bán kính %d ô" % r if r else "")
    if mode == "noise":
        v = city.society.noise_at(city, b) if b else _tile_noise(city, *t)
        return "%s: tiếng ồn %.1f%s" % (name, v, " – nhà ở đây tiền thuê giảm %d%%" % round(
            min(city.society.N["rent_max"], v * city.society.N["rent_per"]) * 100) if city.society.N and v > 0.5 else "")
    if mode == "status" and b:
        if city.is_broken(b):
            st = "đã hỏng hẳn"
        elif b.abandoned:
            st = "bị bỏ hoang vì ô nhiễm"
        elif city.is_worn(b):
            st = "xuống cấp (độ bền %d%%)" % b.cond
        elif city.wear_rate(b) > 0:
            st = "tốt (độ bền %d%%)" % b.cond
        else:
            st = "tốt"
        req = city.requests.of(b)
        if req:
            from .citizens import TYPES
            st += " • dân yêu cầu: %s" % TYPES[req["type"]][0]
        return "%s: %s, thu nhập %+d/lượt" % (name, st, b.income)
    return name
