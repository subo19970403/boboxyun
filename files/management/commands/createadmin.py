r"""创建 / 重置管理员账号。

用法（在 C:\Users\小苏\Desktop\deepcode\boboxyun 下）：
    python manage.py createadmin                    # 交互输入密码（不回显）
    python manage.py createadmin --username subo    # 指定用户名
    set BOBOXYUN_ADMIN_PASSWORD=xxx && python manage.py createadmin   # 非交互（CI/脚本）

密码只以单向哈希（bcrypt）存库，命令不会把密码写进任何日志或文件。
"""
from __future__ import annotations

import getpass
import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "创建或重置 boboxyun 管理员账号（网页端不开放注册）"

    def add_arguments(self, parser):
        parser.add_argument("--username", default="admin", help="用户名，默认 admin")
        parser.add_argument(
            "--password",
            default=None,
            help="密码；不传则交互式输入（推荐，避免进入 shell 历史）",
        )

    def handle(self, *args, **options):
        username = (options["username"] or "").strip()
        if not username:
            raise CommandError("用户名不能为空")

        password = options["password"] or os.environ.get("BOBOXYUN_ADMIN_PASSWORD")
        if not password:
            password = getpass.getpass("请输入管理员密码（不回显）: ")
            confirm = getpass.getpass("请再输入一次确认: ")
            if password != confirm:
                raise CommandError("两次输入不一致，已取消")

        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError("密码不符合要求：" + "；".join(exc.messages)) from exc

        User = get_user_model()
        with transaction.atomic():
            user, created = User.objects.get_or_create(username=username)
            user.is_active = True
            user.is_staff = True
            user.is_superuser = True
            user.set_password(password)  # 单向哈希（bcrypt）
            user.save()

        action = "已创建" if created else "已重置密码"
        self.stdout.write(self.style.SUCCESS(f"{action}管理员账号：{username}"))
        self.stdout.write("密码已按 bcrypt 单向哈希存储，原始密码不会保存。")
