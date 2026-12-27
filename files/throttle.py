"""登录失败限速。

思路：以 (来源 IP, 用户名) 为键统计窗口内的失败次数；达到上限后锁定一段时间，
期间即便密码正确也拒绝登录（防止暴力破解 + 撞库）。
"""
from __future__ import annotations

from django.conf import settings
from django.core.cache import cache


def _client_ip(request) -> str:
    # 部署在可信反向代理后可用 X-Forwarded-For；默认只信 REMOTE_ADDR
    return request.META.get("REMOTE_ADDR", "unknown")


def _key(request, username: str) -> str:
    return f"boboxyun:login:{_client_ip(request)}:{username.lower()[:150]}"


def _lock_key(request, username: str) -> str:
    return _key(request, username) + ":lock"


def is_locked(request, username: str) -> bool:
    return cache.get(_lock_key(request, username)) is not None


def record_failure(request, username: str) -> None:
    key = _key(request, username)
    window = settings.BOBOXYUN_LOGIN_LOCK_SECONDS
    failures = cache.get(key, 0) + 1
    cache.set(key, failures, window)
    if failures >= settings.BOBOXYUN_LOGIN_MAX_FAILURES:
        cache.set(_lock_key(request, username), failures, window)
        cache.delete(key)


def reset(request, username: str) -> None:
    cache.delete(_key(request, username))
    cache.delete(_lock_key(request, username))


def clear_all() -> None:
    """仅测试用。"""
    cache.clear()
