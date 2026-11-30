"""Đo độ phủ kiểm thử (dòng lệnh đã chạy) chỉ bằng thư viện chuẩn – cần Python 3.12+ (sys.monitoring).

    python tools/coverage_lite.py              # chạy toàn bộ tests/ rồi in % dòng đã chạy của từng file trong game/
    python tools/coverage_lite.py --missing city   # liệt kê các dòng chưa chạy của file có tên chứa "city"

Không cần cài gói "coverage". Kết quả xấp xỉ: chỉ đếm dòng có mã thực thi (theo co_lines của Python).
"""
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game") + os.sep


def executable_lines(path):
    src = open(path, encoding="utf-8").read()
    code = compile(src, path, "exec")
    lines = set()
    stack = [code]
    while stack:
        co = stack.pop()
        for _s, _e, ln in co.co_lines():
            if ln is not None:
                lines.add(ln)
        stack += [c for c in co.co_consts if isinstance(c, types.CodeType)]
    # bỏ dòng docstring/chú thích đứng riêng (co_lines có thể ghi số dòng của docstring)
    text = src.split("\n")
    return {ln for ln in lines if ln <= len(text) and text[ln - 1].strip() and not text[ln - 1].strip().startswith("#")}


def main():
    if not hasattr(sys, "monitoring"):
        print("Cần Python 3.12 trở lên.")
        return 2
    for _s in (sys.stdout, sys.stderr):
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    hit = {}
    mon = sys.monitoring
    TOOL = mon.COVERAGE_ID

    def on_line(code, line):
        f = code.co_filename
        if f.startswith(GAME):
            hit.setdefault(f, set()).add(line)
        return mon.DISABLE              # mỗi dòng chỉ cần ghi một lần → nhanh

    mon.use_tool_id(TOOL, "coverage_lite")
    mon.register_callback(TOOL, mon.events.LINE, on_line)
    mon.set_events(TOOL, mon.events.LINE)
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    sys.argv = [sys.argv[0]] + [a for a in sys.argv[1:] if a.startswith("--filter=")]
    import run_all
    try:
        run_all.main()
    except SystemExit:
        pass
    mon.set_events(TOOL, 0)
    mon.free_tool_id(TOOL)
    rows = []
    for base, _d, files in os.walk(GAME):
        for fn in files:
            if fn.endswith(".py"):
                path = os.path.join(base, fn)
                ex = executable_lines(path)
                got = hit.get(path, set()) & ex
                rows.append((os.path.relpath(path, ROOT), len(ex), len(got), sorted(ex - got)))
    rows.sort(key=lambda r: r[2] / max(1, r[1]))
    total_ex = sum(r[1] for r in rows)
    total_hit = sum(r[2] for r in rows)
    print("\n%-36s %7s %7s %6s" % ("File", "Dòng", "Đã chạy", "%"))
    for name, ex, got, _m in rows:
        print("%-36s %7d %7d %5.0f%%" % (name, ex, got, 100.0 * got / max(1, ex)))
    print("%-36s %7d %7d %5.1f%%" % ("TỔNG", total_ex, total_hit, 100.0 * total_hit / max(1, total_ex)))
    if "--missing" in sys.argv[0:] or any(a == "--missing" for a in sys.orig_argv):
        key = sys.orig_argv[-1]
        for name, ex, got, miss in rows:
            if key in name:
                print("\n%s – dòng chưa chạy: %s" % (name, ", ".join(map(str, miss))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
