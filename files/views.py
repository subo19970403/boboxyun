"""boboxyun 视图：登录、登出、文件列表/上传/下载/删除/建目录。

安全约定：
- 除 login_view / logout_view 外，全部 @login_required；
- 所有写操作都是 POST + CSRF；
- 登录失败只回滚一句"用户名或密码错误"，不区分究竟是用户名还是密码错；
- 任何地方都不记录、不返回密码。
"""
from __future__ import annotations

import logging

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import SuspiciousFileOperation
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme, urlencode
from django.views.decorators.http import require_http_methods, require_POST

from . import storage, throttle

logger = logging.getLogger("files")


# ------------------------------------------------------------------ 登录 / 登出
@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect("files:list")

    error: str | None = None
    username = ""

    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""

        if throttle.is_locked(request, username):
            error = "失败次数过多，请稍后再试。"
        else:
            user = authenticate(request, username=username, password=password)
            if user is not None and user.is_active:
                throttle.reset(request, username)
                login(request, user)
                nxt = request.POST.get("next") or request.GET.get("next") or ""
                if not url_has_allowed_host_and_scheme(
                    nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()
                ):
                    nxt = reverse("files:list")
                return redirect(nxt)
            throttle.record_failure(request, username)
            # 统一错误文案，不泄露用户名是否存在
            error = "用户名或密码错误。"

    return render(
        request,
        "login.html",
        {"error": error, "username": username, "next": request.GET.get("next", "")},
        status=401 if error else 200,
    )


@require_http_methods(["GET", "POST"])
def logout_view(request):
    logout(request)
    return redirect("login")


# ------------------------------------------------------------------ 文件列表
@login_required
def list_files(request):
    rel = request.GET.get("path", "")
    error = None
    dirs: list[dict] = []
    items: list[dict] = []

    try:
        current = storage.safe_relative(rel).as_posix()
        if current == ".":          # Path("").as_posix() == "." → 根目录用空串表示
            current = ""
        dirs, items = storage.list_entries(current)
        crumbs = storage.breadcrumbs(current)
        rel = current
    except SuspiciousFileOperation:
        error = "路径非法。"
        dirs, items, crumbs, rel = [], [], [], ""
    except OSError as exc:
        error = f"读取目录失败：{exc.strerror or exc}"
        dirs, items, crumbs = [], [], []

    return render(
        request,
        "files/list.html",
        {
            "dirs": dirs,
            "items": items,
            "crumbs": crumbs,
            "current": rel,
            "error": error,
            "root": str(settings.BOBOXYUN_STORAGE_ROOT),
            "max_upload": settings.BOBOXYUN_MAX_UPLOAD_BYTES,
        },
    )


# ------------------------------------------------------------------ 上传
@login_required
@require_POST
def upload_file(request):
    rel = request.POST.get("path", "")
    try:
        target_dir = storage.resolve(rel)
    except SuspiciousFileOperation:
        return HttpResponse("路径非法", status=400)

    if not target_dir.is_dir():
        return HttpResponse("目标不是目录", status=400)

    uploads = request.FILES.getlist("file")
    logger.info(
        "upload request: path=%r content_length=%s files=%d field_names=%s",
        rel,
        request.META.get("CONTENT_LENGTH"),
        len(uploads),
        sorted(request.FILES.keys()),
    )
    if not uploads:
        content_length = request.META.get("CONTENT_LENGTH")
        logger.warning("upload rejected: no file field (content_length=%s, "
                       "request.POST huge => body likely truncated mid-upload)",
                       content_length)
        # 有 body 长度但解析不出文件 = 上传被中途掐断（隧道到期 / 网络断开 / 浏览器取消）
        try:
            body_len = int(content_length or 0)
        except (TypeError, ValueError):
            body_len = 0
        if body_len > 4096:
            return HttpResponse(
                "上传中断：服务端收到了 %d 字节的请求体，但没有解析出完整文件"
                "（常见原因：网络或隧道在传输途中断开）。请重试；"
                "若使用隧道/代理，建议改用 http://127.0.0.1:8000 直连上传大文件。"
                % body_len,
                status=400,
            )
        return HttpResponse("没有选择文件", status=400)

    max_bytes = settings.BOBOXYUN_MAX_UPLOAD_BYTES
    for upload in uploads:
        logger.info("upload file: name=%r size=%d content_type=%r",
                    upload.name, upload.size, getattr(upload, "content_type", None))
        if upload.size > max_bytes:
            return HttpResponse(
                f"文件 {upload.name} 超过上限（{max_bytes // (1024 * 1024)} MB）",
                status=413,
            )
        try:
            filename = storage.sanitize_filename(upload.name)
        except SuspiciousFileOperation:
            return HttpResponse("文件名非法", status=400)

        # 上传流分块写入，避免整文件进内存
        destination = storage.unique_path(target_dir, filename)
        written = 0
        try:
            with open(destination, "wb") as fh:
                for chunk in upload.chunks():
                    fh.write(chunk)
                    written += len(chunk)
        except OSError as exc:
            return HttpResponse(
                f"写入失败：{exc.strerror or exc}（目标：{destination}）"
                f" errno={exc.errno} winerror={getattr(exc, 'winerror', None)}",
                status=500,
            )

        if written != upload.size:
            logger.warning(
                "upload INCOMPLETE: %r -> %s wrote %d of %d bytes",
                upload.name, destination, written, upload.size,
            )
        else:
            logger.info("upload saved: %r -> %s (%d bytes)", upload.name, destination, written)

    return redirect(_list_url(rel))


# ------------------------------------------------------------------ 下载
@login_required
def download_file(request):
    rel = request.GET.get("path", "")
    try:
        target = storage.resolve(rel)
    except SuspiciousFileOperation:
        raise Http404("路径非法")
    if not target.is_file():
        raise Http404("文件不存在")
    # as_attachment 强制下载，避免浏览器内联执行
    return FileResponse(
        open(target, "rb"), as_attachment=True, filename=target.name
    )


# ------------------------------------------------------------------ 删除
@login_required
@require_POST
def delete_entry(request):
    rel = request.POST.get("path", "")
    try:
        target = storage.resolve(rel)
    except SuspiciousFileOperation:
        return HttpResponse("路径非法", status=400)

    if target == storage.storage_root():
        return HttpResponse("不允许删除根目录", status=400)
    if not target.exists():
        return HttpResponse("条目不存在", status=404)

    try:
        if target.is_dir():
            target.rmdir()  # 只允许删空目录，避免误删整棵树
        else:
            target.unlink()
    except OSError as exc:
        return HttpResponse(f"删除失败：{exc.strerror or exc}", status=409)

    return redirect(_list_url(_parent(rel)))


# ------------------------------------------------------------------ 新建目录
@login_required
@require_POST
def make_directory(request):
    rel = request.POST.get("path", "")
    name = (request.POST.get("name") or "").strip()
    try:
        parent = storage.resolve(rel)
        clean = storage.sanitize_filename(name)
        target = storage.resolve((storage.safe_relative(rel) / clean).as_posix())
    except SuspiciousFileOperation:
        return HttpResponse("名称非法", status=400)

    if not parent.is_dir():
        return HttpResponse("目标不是目录", status=400)
    try:
        target.mkdir(exist_ok=False)
    except FileExistsError:
        return HttpResponse("同名目录已存在", status=409)
    except OSError as exc:
        return HttpResponse(f"创建失败：{exc.strerror or exc}", status=500)

    return redirect(_list_url(rel))


def _list_url(rel: str = "") -> str:
    """生成带 URL 编码 path 参数的列表页地址。"""
    base = reverse("files:list")
    return f"{base}?{urlencode({'path': rel})}" if rel else base


def _parent(rel: str) -> str:
    rel = (rel or "").replace("\\", "/").strip("/")
    return rel.rsplit("/", 1)[0] if "/" in rel else ""
