"""boboxyun 单元测试 / 安全测试。

重点覆盖：
- 未登录一律不能访问（含上传、下载、删除）
- 密码只存 bcrypt 哈希，响应里不出现明文
- 登录失败限速
- 目录穿越防护（path / 文件名两种入口）
- 文件真的写进存储根目录
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from files import storage, throttle

User = get_user_model()
PASSWORD = "bobo-Cloud#2026-x"


class BaseCase(TestCase):
    """所有用例都跑在临时存储目录里，不碰真实的 D:\\BoBoxCloud。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self._override = override_settings(BOBOXYUN_STORAGE_ROOT=self.root)
        self._override.enable()
        throttle.clear_all()
        self.user = User.objects.create_user(
            username="admin", password=PASSWORD, is_staff=True, is_superuser=True
        )

    def tearDown(self):
        self._override.disable()
        self._tmp.cleanup()

    def login(self):
        ok = self.client.login(username="admin", password=PASSWORD)
        self.assertTrue(ok, "登录应成功")


# ------------------------------------------------------------------ 访问控制
class AccessControlTests(BaseCase):
    def test_files_requires_login(self):
        resp = self.client.get("/files/")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp["Location"])

    def test_root_redirects_to_login(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 302)

    def test_anonymous_cannot_upload(self):
        resp = self.client.post(
            reverse("files:upload"),
            {"file": SimpleUploadedFile("a.txt", b"hello")},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp["Location"])
        self.assertEqual(list(self.root.iterdir()), [], "未登录不得写入任何文件")

    def test_anonymous_cannot_download(self):
        (self.root / "secret.txt").write_bytes(b"top secret")
        resp = self.client.get(reverse("files:download") + "?path=secret.txt")
        self.assertEqual(resp.status_code, 302)
        self.assertNotIn(b"top secret", resp.content)

    def test_anonymous_cannot_delete(self):
        target = self.root / "keep.txt"
        target.write_bytes(b"data")
        resp = self.client.post(reverse("files:delete"), {"path": "keep.txt"})
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(target.exists())

    def test_logout_then_blocked(self):
        self.login()
        self.assertEqual(self.client.get("/files/").status_code, 200)
        self.client.post(reverse("logout"))
        self.assertEqual(self.client.get("/files/").status_code, 302)

    def test_no_signup_route(self):
        for path in ("/register/", "/signup/", "/files/register/"):
            self.assertEqual(self.client.get(path).status_code, 404, path)


# ------------------------------------------------------------------ 密码安全
class PasswordSecurityTests(BaseCase):
    def test_password_is_hashed_not_plaintext(self):
        self.user.refresh_from_db()
        self.assertTrue(
            self.user.password.startswith(("bcrypt_sha256$", "bcrypt$", "pbkdf2_")),
            f"密码必须哈希存储，实际：{self.user.password[:20]}",
        )
        self.assertNotIn(PASSWORD, self.user.password)

    def test_login_response_never_contains_password(self):
        resp = self.client.post(
            reverse("login"), {"username": "admin", "password": PASSWORD}
        )
        body = resp.content.decode("utf-8", "ignore")
        self.assertNotIn(PASSWORD, body)

    def test_wrong_password_message_is_generic(self):
        resp = self.client.post(
            reverse("login"), {"username": "admin", "password": "wrong-pass-123"}
        )
        body = resp.content.decode("utf-8", "ignore")
        self.assertEqual(resp.status_code, 401)
        self.assertIn("用户名或密码错误", body)
        self.assertNotIn("不存在", body)  # 不泄露用户名是否存在

    def test_unknown_user_same_message(self):
        resp = self.client.post(
            reverse("login"), {"username": "nobody", "password": "whatever-123"}
        )
        self.assertIn("用户名或密码错误", resp.content.decode("utf-8", "ignore"))

    def test_throttle_locks_after_max_failures(self):
        url = reverse("login")
        for _ in range(5):
            self.client.post(url, {"username": "admin", "password": "bad-password"})
        # 第 6 次即使密码正确也应被拒
        resp = self.client.post(url, {"username": "admin", "password": PASSWORD})
        self.assertEqual(resp.status_code, 401)
        self.assertIn("失败次数过多", resp.content.decode("utf-8", "ignore"))
        self.assertFalse(self.client.session.get("_auth_user_id"))


# ------------------------------------------------------------------ 目录穿越
class PathTraversalTests(BaseCase):
    def test_safe_relative_rejects_parent(self):
        for bad in ("../etc/passwd", "..\\..\\windows", "a/../../b", "/etc/passwd", "C:\\Windows"):
            with self.assertRaises(Exception, msg=f"应拒绝：{bad}"):
                storage.safe_relative(bad)

    def test_resolve_stays_inside_root(self):
        resolved = storage.resolve("sub/dir")
        self.assertTrue(str(resolved).startswith(str(self.root.resolve())))

    def test_upload_path_traversal_rejected(self):
        self.login()
        outside = self.root.parent / "escaped.txt"
        resp = self.client.post(
            reverse("files:upload"),
            {"path": "..", "file": SimpleUploadedFile("evil.txt", b"x")},
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(outside.exists())

    def test_upload_filename_traversal_sanitized(self):
        self.login()
        resp = self.client.post(
            reverse("files:upload"),
            {"path": "", "file": SimpleUploadedFile("../../evil.txt", b"payload")},
        )
        self.assertEqual(resp.status_code, 302)
        stored = list(self.root.iterdir())
        self.assertEqual([p.name for p in stored], ["evil.txt"])
        self.assertEqual(stored[0].read_bytes(), b"payload")

    def test_download_path_traversal_blocked(self):
        outside = self.root.parent / "outside-secret.txt"
        outside.write_bytes(b"secret")
        try:
            self.login()
            resp = self.client.get(reverse("files:download") + "?path=../outside-secret.txt")
            self.assertIn(resp.status_code, (400, 404))
            self.assertNotIn(b"secret", resp.content)
        finally:
            outside.unlink(missing_ok=True)


# ------------------------------------------------------------------ 文件操作
class FileOperationTests(BaseCase):
    def test_upload_writes_into_storage_root(self):
        self.login()
        resp = self.client.post(
            reverse("files:upload"),
            {"path": "", "file": SimpleUploadedFile("hello.txt", b"hello boboxyun")},
        )
        self.assertEqual(resp.status_code, 302)
        target = self.root / "hello.txt"
        self.assertTrue(target.exists())
        self.assertEqual(target.read_bytes(), b"hello boboxyun")

    def test_upload_multiple_files(self):
        self.login()
        files = [
            SimpleUploadedFile("a.txt", b"AAA"),
            SimpleUploadedFile("b.txt", b"BBB"),
        ]
        resp = self.client.post(reverse("files:upload"), {"path": "", "file": files})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual((self.root / "a.txt").read_bytes(), b"AAA")
        self.assertEqual((self.root / "b.txt").read_bytes(), b"BBB")

    def test_upload_into_subdirectory(self):
        self.login()
        (self.root / "docs").mkdir()
        resp = self.client.post(
            reverse("files:upload"),
            {"path": "docs", "file": SimpleUploadedFile("n.txt", b"in subdir")},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue((self.root / "docs" / "n.txt").exists())

    def test_duplicate_upload_does_not_overwrite(self):
        self.login()
        url = reverse("files:upload")
        self.client.post(url, {"path": "", "file": SimpleUploadedFile("dup.txt", b"one")})
        self.client.post(url, {"path": "", "file": SimpleUploadedFile("dup.txt", b"two")})
        self.assertEqual((self.root / "dup.txt").read_bytes(), b"one")
        self.assertEqual((self.root / "dup (1).txt").read_bytes(), b"two")

    def test_download_returns_content_as_attachment(self):
        self.login()
        (self.root / "report.txt").write_bytes(b"downloaded!")
        resp = self.client.get(reverse("files:download") + "?path=report.txt")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(b"".join(resp.streaming_content), b"downloaded!")
        self.assertIn("attachment", resp["Content-Disposition"])

    def test_list_shows_files_and_dirs(self):
        self.login()
        (self.root / "sub").mkdir()
        (self.root / "f.txt").write_bytes(b"123")
        resp = self.client.get("/files/")
        body = resp.content.decode("utf-8", "ignore")
        self.assertIn("f.txt", body)
        self.assertIn("sub", body)

    def test_mkdir(self):
        self.login()
        resp = self.client.post(reverse("files:mkdir"), {"path": "", "name": "photos"})
        self.assertEqual(resp.status_code, 302)
        self.assertTrue((self.root / "photos").is_dir())

    def test_delete_file(self):
        self.login()
        target = self.root / "bye.txt"
        target.write_bytes(b"bye")
        resp = self.client.post(reverse("files:delete"), {"path": "bye.txt"})
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(target.exists())

    def test_delete_non_empty_dir_refused(self):
        self.login()
        d = self.root / "full"
        d.mkdir()
        (d / "x.txt").write_bytes(b"x")
        resp = self.client.post(reverse("files:delete"), {"path": "full"})
        self.assertEqual(resp.status_code, 409)
        self.assertTrue(d.is_dir())

    def test_delete_root_refused(self):
        self.login()
        resp = self.client.post(reverse("files:delete"), {"path": ""})
        self.assertEqual(resp.status_code, 400)
        self.assertTrue(self.root.is_dir())

    def test_csrf_enforced(self):
        from django.test import Client

        strict = Client(enforce_csrf_checks=True)
        strict.login(username="admin", password=PASSWORD)
        resp = strict.post(reverse("files:delete"), {"path": "x.txt"})
        self.assertEqual(resp.status_code, 403, "缺少 CSRF token 必须被拒绝")


# ------------------------------------------------------------------ 管理命令
class CreateAdminCommandTests(BaseCase):
    def test_createadmin_creates_hashed_user(self):
        from django.core.management import call_command

        call_command("createadmin", "--username", "boss", "--password", "Boss-Pass#2026x")
        user = User.objects.get(username="boss")
        self.assertTrue(user.check_password("Boss-Pass#2026x"))
        self.assertTrue(
            user.password.startswith(("bcrypt_sha256$", "bcrypt$", "pbkdf2_"))
        )

    def test_createadmin_rejects_weak_password(self):
        from django.core.management import call_command
        from django.core.management.base import CommandError

        with self.assertRaises(CommandError):
            call_command("createadmin", "--username", "weak", "--password", "12345678")
