"""Task 4 – Script mô phỏng hàng trăm ván để chỉnh cân bằng.

Ví dụ:
    python tools/simulate.py                       # dùng data/balance.json, 8 ván/màn/bot
    python tools/simulate.py --runs 20
    python tools/simulate.py --compare data/balance_before.json data/balance.json
    python tools/simulate.py --demo 5              # Task 1: chạy 5 lượt liên tiếp và in trạng thái

Kết quả: bảng tỷ lệ thắng theo giai đoạn + file docs/balance_report.md
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for _s in (sys.stdout, sys.stderr):  # console Windows (cp1252) không in được tiếng Việt
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

from game.config import load_balance, BASE_DIR  # noqa: E402
from game.levels import LEVELS, build_levels  # noqa: E402
from game.bots import play, perk_plan, stars_before  # noqa: E402
from game.city import City  # noqa: E402

BOT_LIST = ("balanced", "casual", "greedy", "random")


def run(bal, runs, levels=None, bots=BOT_LIST, with_perks=False):
    levels = levels or build_levels(bal.get("level_tuning"))
    res = {}  # (bot, level) -> list[(won, stars, turns)]
    for L in levels:
        perks = perk_plan(bal, stars_before(L["id"])) if with_perks and bal.get("perks") else None
        for bot in bots:
            out = []
            for s in range(runs):
                c = play(bal, L, bot, seed=s, perks=perks)
                out.append((c.finished == "win", c.stars(), c.turn))
            res[(bot, L["id"])] = out
    return res


def phase_table(res, levels=None):
    levels = levels or LEVELS
    rows = []
    for ph, rng in ((1, range(1, 13)), (2, range(13, 29)), (3, range(29, 49))):
        row = [ph]
        for bot in BOT_LIST:
            v = [w for n in rng for (w, _, _) in res[(bot, n)]]
            row.append(100.0 * sum(v) / max(1, len(v)))
        st = [s for n in rng for (w, s, _) in res[("balanced", n)] if w]
        row.append(sum(st) / max(1, len(st)))
        rows.append(row)
    return rows


def level_rows(res):
    rows = []
    for L in LEVELS:
        n = L["id"]
        b = res[("balanced", n)]
        wins = [x for x in b if x[0]]
        rows.append((n, 100.0 * len(wins) / len(b),
                     100.0 * sum(x[0] for x in res[("casual", n)]) / len(b),
                     100.0 * sum(x[0] for x in res[("greedy", n)]) / len(b),
                     100.0 * sum(x[0] for x in res[("random", n)]) / len(b),
                     sum(x[2] for x in wins) / max(1, len(wins)), L["turns"],
                     sum(x[1] for x in wins) / max(1, len(wins))))
    return rows


def fmt_phase(rows, title):
    s = ["### " + title, "", "| Giai đoạn | Người chơi giỏi | Người chơi phổ thông | Chỉ chạy theo tiền | Xây ngẫu nhiên | Sao TB (giỏi) |",
         "|---|---|---|---|---|---|"]
    for ph, a, a2, b, c, st in rows:
        s.append("| %d | %.0f%% | %.0f%% | %.0f%% | %.0f%% | %.2f |" % (ph, a, a2, b, c, st))
    return "\n".join(s)


def expert_compare(bal, runs):
    """Tỷ lệ thắng và số sao: bot giỏi (chỉ nội dung gốc) so với bot chuyên gia (nghiên cứu, trạm pin, mua đất,
    làn xe đạp, trường học, đáp ứng yêu cầu của dân). Chênh lệch cho biết nội dung mới mạnh tới đâu."""
    t0 = time.time()
    res = run(bal, runs, bots=("balanced", "expert"))
    print("| Giai đoạn | Giỏi: thắng | Chuyên gia: thắng | Giỏi: sao TB | Chuyên gia: sao TB |")
    print("|---|---|---|---|---|")
    for ph, rng in ((1, range(1, 13)), (2, range(13, 29)), (3, range(29, 49))):
        row = []
        for bot in ("balanced", "expert"):
            v = [x for n in rng for x in res[(bot, n)]]
            wins = [x for x in v if x[0]]
            row.append((100.0 * len(wins) / len(v), sum(x[1] for x in wins) / max(1, len(wins))))
        print("| %d | %.0f%% | %.0f%% | %.2f | %.2f |" % (ph, row[0][0], row[1][0], row[0][1], row[1][1]))
    print("\n(%.1fs)" % (time.time() - t0))


def perks_compare(bal, runs):
    """Tỷ lệ thắng khi người chơi đã mua nâng cấp sao (theo số sao ước tính kiếm được trước mỗi màn) so với khi chưa mua."""
    t0 = time.time()
    rows = []
    for label, wp in (("Chưa mua nâng cấp", False), ("Có nâng cấp sao", True)):
        res = run(bal, runs, bots=("balanced", "casual"), with_perks=wp)
        row = [label]
        for ph, rng in ((1, range(1, 13)), (2, range(13, 29)), (3, range(29, 49))):
            for bot in ("balanced", "casual"):
                v = [x[0] for n in rng for x in res[(bot, n)]]
                row.append(100.0 * sum(v) / len(v))
        rows.append(row)
    print("| | GĐ1 giỏi | GĐ1 phổ thông | GĐ2 giỏi | GĐ2 phổ thông | GĐ3 giỏi | GĐ3 phổ thông |")
    print("|---|---|---|---|---|---|---|")
    for r in rows:
        print("| %s | %s |" % (r[0], " | ".join("%.0f%%" % v for v in r[1:])))
    for n in (13, 29, 48):
        owned = perk_plan(bal, stars_before(n))
        print("Màn %d: ~%d sao → %s" % (n, stars_before(n), ", ".join("%s bậc %d" % (k, t) for k, t in owned.items())))
    print("\n(%.1fs)" % (time.time() - t0))


def demo(turns):
    bal = load_balance()
    L = LEVELS[0]
    c = City(bal, L)
    M = c.margin   # góc đất ban đầu (bản đồ có thêm vành đất hoang để mở rộng)
    c.place("house", M, M)
    c.place("walkway", M + 1, M)
    c.place("windmill", M, M + 1)
    print("Màn 1 – %s" % ", ".join(g[3] for g in L["goals"]))
    for _ in range(turns):
        c.step()
        print(c.summary_line())
        for kind, m in c.messages:
            print("   *", kind, m)
        c.messages.clear()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=8)
    ap.add_argument("--balance", default=None)
    ap.add_argument("--compare", nargs=2, metavar=("BEFORE", "AFTER"))
    ap.add_argument("--demo", type=int, default=0)
    ap.add_argument("--levels", action="store_true", help="in chi tiết từng màn")
    ap.add_argument("--perks", action="store_true",
                    help="so sánh tỷ lệ thắng khi đã mua nâng cấp sao (ước tính theo số sao có trước mỗi màn); không ghi báo cáo")
    ap.add_argument("--expert", action="store_true",
                    help="so sánh bot giỏi với bot chuyên gia (dùng cả nội dung mới); không ghi báo cáo")
    a = ap.parse_args()
    if a.demo:
        demo(a.demo)
        return
    if a.perks:
        perks_compare(load_balance(a.balance), a.runs)
        return
    if a.expert:
        expert_compare(load_balance(a.balance), a.runs)
        return
    t0 = time.time()
    report = ["# Báo cáo cân bằng game Green City", "",
              "Mỗi màn chơi %d ván cho mỗi bot (seed sự kiện khác nhau)." % a.runs, ""]
    if a.compare:
        for label, path in (("TRƯỚC khi chỉnh (" + os.path.basename(a.compare[0]) + ")", a.compare[0]),
                            ("SAU khi chỉnh (" + os.path.basename(a.compare[1]) + ")", a.compare[1])):
            res = run(load_balance(path), a.runs)
            txt = fmt_phase(phase_table(res), "Tỷ lệ thắng " + label)
            print(txt + "\n")
            report += [txt, ""]
        last = res
    else:
        bal = load_balance(a.balance)
        last = run(bal, a.runs)
        txt = fmt_phase(phase_table(last), "Tỷ lệ thắng – " + bal.get("version", ""))
        print(txt)
        report += [txt, ""]
    rows = level_rows(last)
    if a.levels:
        for r in rows:
            print("Màn %2d  giỏi %3.0f%%  phổ thông %3.0f%%  tham %3.0f%%  ngẫu nhiên %3.0f%%  lượt TB %5.1f/%d  sao %.1f" % r)
    report += ["### Chi tiết từng màn (bộ tham số sau cùng)", "",
               "| Màn | Giỏi | Phổ thông | Tham tiền | Ngẫu nhiên | Lượt TB khi thắng (giỏi) | Giới hạn | Sao TB |",
               "|---|---|---|---|---|---|---|---|"]
    report += ["| %d | %.0f%% | %.0f%% | %.0f%% | %.0f%% | %.1f | %d | %.1f |" % r for r in rows]
    os.makedirs(os.path.join(BASE_DIR, "docs"), exist_ok=True)
    with open(os.path.join(BASE_DIR, "docs", "balance_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
    print("\n(%.1fs) Đã ghi docs/balance_report.md" % (time.time() - t0))


if __name__ == "__main__":
    main()
