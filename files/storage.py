"""文件存储层 —— 所有路径都必须经过这里做安全校验。

安全要点：
1. 任何来自用户输入的路径片段都要先经过 safe_relative()；
2. 落盘/读取前统一 resolve() 到绝对路径，并校验仍在存储根目录内（防目录穿越）；
3. 文件名做清洗，去掉目录部分、控制字符，拒绝 "." / ".." / 空名。
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from django.conf import settings
from django.core.exceptions import SuspiciousFileOperation

# 控制字符（含 \x00）不允许出现在文件名里
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")
_ILLEGAL_WINDOWS = re.compile(r'[<>:"|?*]')
_MAX_NAME_LEN = 200


# ------------------------------------------------------------------ 根目录
def storage_root() -> Path:
    """返回存储根目录（不存在则创建），并保证是绝对路径。"""
    root = Path(settings.BOBOXYUN_STORAGE_ROOT).expanduser()
    root.mkdir(parents=True, exist_ok=True)
    return root.resolve()


# ------------------------------------------------------------------ 路径校验
def safe_relative(rel: str | None) -> Path:
    """把用户给的相对路径规范化；含 ".." 或绝对路径一律拒绝。"""
    if not rel:
        return Path()
    text = str(rel).replace("\\", "/").strip()
    if "\x00" in text:
        raise SuspiciousFileOperation("路径包含非法字符")
    if text.startswith("/") or re.match(r"^[A-Za-z]:", text):
        raise SuspiciousFileOperation("不允许使用绝对路径")
    parts: list[str] = []
    for part in text.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            raise SuspiciousFileOperation("不允许使用 .. 越级访问")
        parts.append(part)
    return Path(*parts) if parts else Path()


def resolve(rel: str | None) -> Path:
    """把相对路径解析成存储根目录内的绝对路径，越界直接抛异常。"""
    root = storage_root()
    target = (root / safe_relative(rel)).resolve()
    if target != root and root not in target.parents:
        raise SuspiciousFileOperation("路径越出了存储根目录")
    return target


def rel_of(path: Path) -> str:
    """把绝对路径转成相对根目录的 posix 风格路径（用于回显/链接）。"""
    root = storage_root()
    rel = path.resolve().relative_to(root)
    return "" if str(rel) == "." else rel.as_posix()


# ------------------------------------------------------------------ 文件名
def sanitize_filename(name: str) -> str:
    """清洗上传上来的文件名：去掉目录部分与危险字符。"""
    raw = str(name or "")
    # 浏览器/攻击者可能给出 C:\x\y\z.txt 或 ../../x
    base = raw.replace("\\", "/").split("/")[-1].strip()
    base = _CONTROL_CHARS.sub("", base)
    if os.name == "nt":
        base = _ILLEGAL_WINDOWS.sub("_", base)
    base = base.strip().rstrip(". ")  # Windows 不允许结尾的点/空格
    if base in ("", ".", ".."):
        raise SuspiciousFileOperation("非法文件名")
    if len(base) > _MAX_NAME_LEN:
        stem, dot, ext = base.rpartition(".")
        if dot and len(ext) <= 16:
            base = stem[: _MAX_NAME_LEN - len(ext) - 1] + "." + ext
        else:
            base = base[:_MAX_NAME_LEN]
    return base


def unique_path(directory: Path, filename: str) -> Path:
    """同名文件自动加 (1)(2)… 避免覆盖已存在的文件。"""
    candidate = directory / filename
    if not candidate.exists():
        return candidate
    stem, dot, ext = filename.rpartition(".")
    if not dot:
        stem, ext = filename, ""
    for i in range(1, 1000):
        name = f"{stem} ({i}).{ext}" if dot else f"{stem} ({i})"
        candidate = directory / name
        if not candidate.exists():
            return candidate
    raise SuspiciousFileOperation("同名文件过多")


# ------------------------------------------------------------------ 目录列举
def _human(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{size} B"


def list_entries(rel: str | None = None) -> tuple[list[dict], list[dict]]:
    """列目录，返回 (目录列表, 文件列表)，按名称排序。"""
    target = resolve(rel)
    if not target.is_dir():
        raise SuspiciousFileOperation("不是目录")
    dirs: list[dict] = []
    items: list[dict] = []
    for entry in sorted(target.iterdir(), key=lambda p: p.name.lower()):
        try:
            stat = entry.stat()
        except OSError:
            continue
        row = {
            "name": entry.name,
            "rel": rel_of(entry),
            "mtime": stat.st_mtime,
            "size": stat.st_size,
            "size_h": _human(stat.st_size),
            "is_dir": entry.is_dir(),
        }
        (dirs if entry.is_dir() else items).append(row)
    return dirs, items


def breadcrumbs(rel: str | None) -> list[dict]:
    """生成面包屑：[{name, rel}]。"""
    rel_path = safe_relative(rel)
    crumbs: list[dict] = []
    acc = Path()
    for part in rel_path.parts:
        acc = acc / part
        crumbs.append({"name": part, "rel": acc.as_posix()})
    return crumbs
