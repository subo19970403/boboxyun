# boboxyun · 待办事项

> 更新：2026-12-29 23:49   |   对应 REQ-006（M1）

---

## 🔴 现在就能做（3 分钟）

- [ ] **push 那批提交**（使用指导 + 待办，已提交本地 `8cf5dcc` / `654c76c`）

  ```powershell
  cd C:\Users\小苏\Desktop\deepcode\boboxyun
  git push
  ```

  > 我这边连不上 TLS（`SEC_E_NO_CREDENTIALS`），推不了，只能你执行。
  > 推完 GitHub Pages 会自动重新部署站点。

- [ ] **在 `deliverables/REQ-006-验收清单.md` 勾「验收通过」**
  填验收日期 + 验收人 + 备注（可以写「本地 15 项通过；外网经 serveo 隧道验证可达」）
  或者直接告诉我「通过」，我帮你收尾（发布说明 + 需求池改已交付）

---

## 🟡 3 天后要做（域名）

> is-a.dev 今天查还没生效（CNAME 仍为空），已等 3 天。
> 建议 1-2 天后去 PR 页面瞄一眼。

- [ ] **看 PR 状态**：<https://github.com/is-a.dev/register/pull/68063>

  | 状态 | 处理 |
  |---|---|
  | 🟣 Merged | 走下面三步 |
  | 🟢 Open 且维护者留言 | 按留言改（同一个 PR） |
  | 🔴 Closed | 看拒绝理由，改完重提 |

- [ ] **确认 DNS**（合并后等几分钟到几小时）

  ```powershell
  Resolve-DnsName boboxyun.is-a.dev -Type CNAME -Server 8.8.8.8
  # 期望 NameHost : subo19970403.github.io
  ```

- [ ] **接上域名**（3 条命令 + 2 个设置）

  ```powershell
  cd C:\Users\小苏\Desktop\deepcode\boboxyun
  git mv CNAME.pending CNAME
  git commit -m "chore: enable custom domain boboxyun.is-a.dev"
  git push
  ```

  然后 <https://github.com/subo19970403/boboxyun/settings/pages> → **Custom domain** 填
  `boboxyun.is-a.dev` → Save → 等绿色对勾 → 勾 **Enforce HTTPS**

---

## 🟢 想做就做（可选）

- [ ] **验证那张 3.5MB 的图**（本地走 127.0.0.1，不走隧道）

  ```cmd
  cd /d C:\Users\小苏\Desktop\deepcode\boboxyun
  svc-stop.cmd
  svc-start.cmd
  ```
  浏览器开 <http://127.0.0.1:8000/> → 登录 → 上传 `IMG_5881.JPEG`
  ```cmd
  type logs\server-8000.err.log | findstr /i upload
  dir D:\BoBoxCloud\IMG_5881*
  ```
  期望：`upload saved: 'IMG_5881.JPEG' ... (3670016 bytes)` + 文件大小 3,670,016

- [ ] ~~把 `使用指导.md` 改成 `USAGE.md`~~ ✅ 已完成（改名 `USAGE.md`，避免中文文件名 404）
  可以再给 `index.html` 加一个「Documentation」入口指向它

- [ ] **serveo 隧道想活更久**：<https://console.serveo.net/ssh/keys> 注册 + 加 SSH 公钥

- [ ] **清理测试残留**（可选）

  ```cmd
  del D:\BoBoxCloud\_cmd_test.txt D:\BoBoxCloud\_syspy_test.txt 2>nul
  rmdir D:\BoBoxCloud\_probe_dir 2>nul
  ```

---

## ⏭️ 下一阶段（M2，还没开始）

- [ ] 分片上传 / 断点续传（大文件体验）
- [ ] 外链分享（有效期 + 访问密码）
- [ ] 把 `boboxyun` 源码推上去后，补 docs 网页（顺便帮 is-a.dev 审核）

---

## ⏭️ 再后面（M3 / 长期）

- [ ] 多用户 + 目录级权限
- [ ] S3 兼容对象存储后端
- [ ] Docker 镜像 + 一键部署
- [ ] **公网长期可访问**：需要一台有公网 IP 的服务器
  （Nginx/Caddy 反代 + 证书 + `BOBOXYUN_HTTPS=1` + `BOBOXYUN_ALLOWED_HOSTS` 设成域名）
- [ ] 把「公网可访问」立成 **REQ-007**

---

## ⚠️ 两条必须记住的红线

1. **`db.sqlite3`、`.secret_key`、`logs\` 绝不能提交**（仓库是 Public）
   —— 每次 `git add` 后先 `git status` 看一眼。
2. **虚拟环境必须待在 `D:\boboxyun-venv`**（工作区内的 venv 会被沙箱限权，写不了 D 盘）。
   验证：`D:\boboxyun-venv\Scripts\python.exe probe.py` 应 6/6 成功。

---

## 📌 日常就两条命令

```cmd
cd /d C:\Users\小苏\Desktop\deepcode\boboxyun
svc-start.cmd      :: 后台启动  →  http://127.0.0.1:8000/
svc-stop.cmd       :: 停止
```

详见 `USAGE.md`
