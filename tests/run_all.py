"""Chạy toàn bộ kiểm thử mà không cần cài pytest:  python tests/run_all.py  [từ khóa lọc]

Nếu đã cài pytest thì dùng  python -m pytest tests  cũng được (các file viết theo kiểu pytest).
"""
import importlib
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for _s in (sys.stdout, sys.stderr):          # console Windows không in được tiếng Việt
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


def main():
    flt = sys.argv[1] if len(sys.argv) > 1 else ""
    mods = sorted(f[:-3] for f in os.listdir(HERE) if f.startswith("test_") and f.endswith(".py"))
    passed, failed = 0, []
    t0 = time.time()
    for name in mods:
        mod = importlib.import_module(name)
        for fn_name in [n for n in dir(mod) if n.startswith("test_") and callable(getattr(mod, n))]:
            full = "%s.%s" % (name, fn_name)
            if flt and flt not in full:
                continue
            t = time.time()
            try:
                getattr(mod, fn_name)()
                passed += 1
                print("  ĐẠT   %-58s %5.1fs" % (full, time.time() - t))
            except Exception:
                failed.append(full)
                print("  LỖI   %s" % full)
                traceback.print_exc()
    print("\n%d đạt, %d lỗi (%.1fs)" % (passed, len(failed), time.time() - t0))
    for f in failed:
        print("   ✗", f)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
