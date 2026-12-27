"""Python 写入探针 —— 定位"PowerShell 能写、Python 不能写"的原因。

用法（在 C:\\Users\\小苏\\Desktop\\deepcode\\boboxyun 下）：
    .\\.venv\\Scripts\\python.exe probe.py

会依次尝试在几个目录写文件，报告成功/失败，用完自动清理。
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

TARGETS = [
    ("D 盘根目录", Path(r"D:\_boboxyun_probe.txt")),
    ("D:\\BoBoxCloud", Path(r"D:\BoBoxCloud\_boboxyun_probe.txt")),
    ("D:\\BoBoxCloud\\子目录", Path(r"D:\BoBoxCloud\_probe_dir\_probe.txt")),
    ("仓库目录（已知可写）", Path(__file__).resolve().parent / "_boboxyun_probe.txt"),
    ("系统临时目录", Path(tempfile.gettempdir()) / "_boboxyun_probe.txt"),
    ("桌面", Path.home() / "Desktop" / "_boboxyun_probe.txt"),
]


def main() -> int:
    print(f"python : {sys.executable}")
    print(f"user   : {os.environ.get('USERNAME')}")
    print(f"cwd    : {os.getcwd()}")
    print()

    ok = 0
    for label, path in TARGETS:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(b"probe")
            print(f"  [成功] {label:24} {path}")
            ok += 1
            try:
                path.unlink()
            except OSError:
                pass
        except OSError as exc:
            print(f"  [失败] {label:24} {path}")
            print(f"          {type(exc).__name__} errno={exc.errno} "
                  f"winerror={getattr(exc, 'winerror', None)} -> {exc}")

    print()
    print(f"成功 {ok}/{len(TARGETS)}")
    print()
    print("判读：")
    print("  - 只有 D:\\BoBoxCloud 失败、D 盘根目录成功 -> 该目录本身的限制")
    print("  - D 盘全失败、仓库目录/临时目录成功       -> Python 被安全软件限制写 D 盘")
    print("  - 仓库目录也失败                          -> 整个 Python 进程写盘被拦")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
