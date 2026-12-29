# boboxyun

> 自托管的云文件管理系统 · Self-hosted cloud file manager

官网 / Website: <https://boboxyun.is-a.dev>
仓库 / Repository: <https://github.com/subo19970403/boboxyun>

---

## 状态 · Status

🚧 **早期开发中 / Early development**

**M1 已可运行**：登录后即可管理文件，上传的文件直接落到本机 `D:\BoBoxCloud\`。

```cmd
cd /d C:\Users\小苏\Desktop\deepcode\boboxyun

:: 虚拟环境放工作区外（见 SERVER.md 排障一节）
D:\boboxyun-venv\Scripts\python.exe manage.py migrate
D:\boboxyun-venv\Scripts\python.exe manage.py createadmin --username subo
D:\boboxyun-venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

或直接 `.\run.cmd`（会自动挑用 `D:\boboxyun-venv` 里的 Python）。

📖 **完整使用手册：[USAGE.md](./USAGE.md)** —— 启动/停止、功能用法、
环境变量、公网隧道、排障手册、常见任务速查。

安全设计与完整说明见 [SERVER.md](./SERVER.md)。

> ⚠️ 本仓库是 Public 且由 GitHub Pages 直接从 `main` 根目录发布：
> `db.sqlite3`、`.secret_key`、`.venv` 已在 `.gitignore` 中排除，**请勿强制提交**。

---

## 功能 · Features

| 能力 | 状态 | 说明 |
|---|---|---|
| 登录保护 | ✅ M1 | 单管理员，无注册入口；密码 bcrypt 单向哈希 |
| 文件管理 | ✅ M1 | 上传 / 下载 / 列表 / 删除 / 新建目录 |
| 落盘 `D:\BoBoxCloud` | ✅ M1 | 存储根目录可配置（`BOBOXYUN_STORAGE_ROOT`） |
| 分片上传 / 断点续传 | 🚧 M2 | Resumable large-file uploads |
| 外链分享 | 🚧 M2 | 有效期 + 访问密码，可随时撤销 |
| 多用户与权限 | 🚧 M3 | 目录级权限，适合小团队自建 |
| 可插拔存储后端 | 🚧 M3 | 本地磁盘 / S3 兼容对象存储 |
| 一键部署 | 🚧 M3 | Docker，单文件配置即可启动 |
| 默认 HTTPS | 🚧 M3 | 文件传输全程加密 |

---

## 为什么做这个 · Why

商业云盘的问题：

- **配额和限速由别人说了算**，随时可能调整
- **文件不在你手里** —— 停服、封号、涨价都不是你能控制的
- **隐私边界模糊**，企业数据尤其敏感

boboxyun 的思路很简单：**代码给你，文件留给自己。** 一台服务器、一个域名，就能拥有一套自己的文件管理系统。

---

## 路线图 · Roadmap

- [ ] 核心 API：上传 / 下载 / 列表 / 删除
- [ ] 分片上传与断点续传
- [ ] 外链分享（有效期、密码）
- [ ] 多用户与权限
- [ ] S3 兼容存储后端
- [ ] Docker 镜像 + 一键部署脚本
- [ ] 文档站与在线演示

---

## 参与 · Contributing

项目尚未开源发布，欢迎先 Star 关注。发布后欢迎提 Issue / PR。

---

## 许可 · License

待定（TBD）。
