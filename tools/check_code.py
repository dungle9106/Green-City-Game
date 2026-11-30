"""Kiểm tra mã nguồn nhanh, chỉ dùng thư viện chuẩn (không cần cài pyflakes):

  1. Tên toàn cục chưa định nghĩa: hàm dùng một tên không có trong module (không import, không định nghĩa)
     và cũng không phải hàm có sẵn của Python → sẽ lỗi NameError khi chạy tới dòng đó.
  2. Import không dùng tới.
  3. Ký tự điều khiển lạ trong mã nguồn (thường do dán nhầm).

    python tools/check_code.py            # kiểm tra game/, server/, tools/, tests/
    python tools/check_code.py game/city.py
"""
import ast
import builtins
import os
import sys
import symtable

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILTINS = set(dir(builtins)) | {"__file__", "__name__", "__doc__", "__spec__", "__builtins__"}


def module_names(tree):
    """Các tên được gán ở cấp module (import, def, class, phép gán, for, with, global…)."""
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for a in node.names:
                names.add((a.asname or a.name).split(".")[0])
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Global):
            names.update(node.names)
    for node in tree.body:
        for t in ast.walk(node):
            if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Store):
                names.add(t.id)
    if any(isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names) for n in ast.walk(tree)):
        names.add("*")
    return names


def undefined_globals(src, path):
    tree = ast.parse(src, path)
    defined = module_names(tree) | BUILTINS
    if "*" in defined:
        return []
    out = []

    def visit(tab):
        for sym in tab.get_symbols():
            if sym.is_parameter() or (sym.is_local() and tab.get_type() != "module"):
                continue        # tham số / biến cục bộ (symtable của 3.13 đôi khi đánh dấu nhầm là global)
            if (sym.is_global() or (tab.get_type() == "module" and sym.is_referenced())) and sym.is_referenced():
                n = sym.get_name()
                if n not in defined:
                    out.append((tab.get_lineno(), n))
        for child in tab.get_children():
            visit(child)
    visit(symtable.symtable(src, path, "exec"))
    return sorted(set(out))


def unused_imports(src, path):
    tree = ast.parse(src, path)
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    # tên được nhắc trong __all__ hoặc chú thích noqa thì bỏ qua
    lines = src.split("\n")
    out = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)) and "noqa" not in lines[node.lineno - 1]:
            for a in node.names:
                n = (a.asname or a.name).split(".")[0]
                if n not in used and a.name != "*":
                    out.append((node.lineno, n))
    return out


def files(args):
    if args:
        return args
    out = []
    for d in ("game", "server", "tools", "tests"):
        for base, _dirs, fs in os.walk(os.path.join(ROOT, d)):
            out += [os.path.join(base, f) for f in fs if f.endswith(".py")]
    return sorted(out)


def main(args):
    problems = 0
    for path in files(args):
        src = open(path, encoding="utf-8").read()
        rel = os.path.relpath(path, ROOT)
        try:
            compile(src, path, "exec")
        except SyntaxError as e:
            print("%s:%s: LỖI CÚ PHÁP: %s" % (rel, e.lineno, e.msg))
            problems += 1
            continue
        for line, name in undefined_globals(src, path):
            print("%s:%d: tên chưa định nghĩa '%s' (trong khối bắt đầu ở dòng này)" % (rel, line, name))
            problems += 1
        for line, name in unused_imports(src, path):
            print("%s:%d: import không dùng '%s'" % (rel, line, name))
            problems += 1
        bad = [i + 1 for i, l in enumerate(src.split("\n")) if any(ord(ch) < 32 and ch not in "\t\r" for ch in l)]
        for line in bad:
            print("%s:%d: có ký tự điều khiển lạ" % (rel, line))
            problems += 1
    print("Không thấy vấn đề nào." if not problems else "%d vấn đề." % problems)
    return 1 if problems else 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
