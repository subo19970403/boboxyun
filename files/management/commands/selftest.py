r"""自检命令：确认存储根目录对当前 Python 进程可写。

用法（在 C:\Users\小苏\Desktop\deepcode\boboxyun 下）：
    .\.venv\Scripts\python.exe manage.py selftest

会打印 Python 进程 / 运行用户，并在一组候选目录里各做一次真实的写入探测，
用来区分：是「整个 Python 进程被限制写磁盘」还是「只有存储根目录不行」。
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand


def _probe(directory: Path) -> str:
    """在目录里试写一个文件，返回结果描述。"""
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return f"不能创建目录  {type(exc).__name__} errno={exc.errno} {exc}"
    probe = directory / ".boboxyun_write_probe"
    try:
        with open(probe, "wb") as fh:
            fh.write(b"probe")
    except OSError as exc:
        return (f"写入失败  {type(exc).__name__} errno={exc.errno} "
                f"winerror={getattr(exc, 'winerror', None)} {exc}")
    try:
        probe.unlink()
    except OSError as exc:
        return f"写入成功但删除失败  {exc}"
    return "可写 ✅"


class Command(BaseCommand):
    help = "自检：存储根目录是否可写（会创建并删除一个临时文件）"

    def handle(self, *args, **options):
        out = self.stdout
        root = Path(settings.BOBOXYUN_STORAGE_ROOT)

        out.write(f"Python      : {sys.executable}")
        out.write(f"运行用户    : {os.environ.get('USERNAME') or '?'}")
        out.write(f"存储根目录  : {root}")
        out.write("")

        out.write("=== 各目录写入探测 ===")
        candidates: list[tuple[str, Path]] = [("存储根目录", root)]
        candidates.append(("仓库目录", Path(settings.BASE_DIR)))
        candidates.append(("系统临时目录", Path(tempfile.gettempdir())))
        home = Path.home()
        candidates.append(("用户目录", home))
        candidates.append(("桌面", home / "Desktop"))

        seen: set[str] = set()
        for label, path in candidates:
            key = str(path).lower()
            if key in seen:
                continue
            seen.add(key)
            out.write(f"  [{label}] {path}")
            out.write(f"      -> {_probe(path)}")

        out.write("")
        out.write(self.style.WARNING(
            "若「存储根目录」失败而「仓库目录」可写 -> 是 Python 进程被安全软件拦了，"
            "或被限制在特定目录。"
        ))
