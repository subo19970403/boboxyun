# boboxyun-server

自托管云文件管理系统 —— 登录后才能访问，密码单向哈希存储，
上传的文件直接落到本机 `D:\BoBoxCloud\`。

- 技术栈：Python 3.11 + Django 5.0.6
- 账号模型：**单管理员**，网页端**不开放注册**
- 密码存储：**bcrypt（bcrypt_sha256，cost=12）** 单向哈希，不保存明文、不写日志

> 代码与站点（`index.html`、`README.md`、`CNAME.pending`）都在同一个仓库目录
> `C:\Users\小苏\Desktop\deepcode\boboxyun\` 下。
> ⚠️ 该仓库是 **Public 且 GitHub Pages 从 main/root 发布** ——
> `.gitignore` 已排除 `db.sqlite3`、`.secret_key`、`.venv`，**千万别 `git add -f` 把它们提交上去**。

---

## 快速开始

> ⚠️ **虚拟环境要建在工作区外面**（例如 `D:\boboxyun-venv`）。
> 在 DSH 沙箱环境下，工作区内的 `.venv` 里的 python 会被降权，
> 表现是「PowerShell/cmd 能写 D 盘，但 `\.venv\Scripts\python.exe` 报
> `PermissionError: [Errno 13] Permission denied`」。详见文末「排障」。
> 用 `probe.py` 可以一秒验证：6/6 成功说明 python 有权限。

```cmd
cd /d C:\Users\小苏\Desktop\deepcode\boboxyun

:: 1) 建虚拟环境（放在工作区外）并装依赖
D:\softwaresetup\python\python.exe -m venv D:\boboxyun-venv
D:\boboxyun-venv\Scripts\python.exe -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple

:: 2) 初始化数据库 + 建管理员账号（密码交互输入，不回显）
D:\boboxyun-venv\Scripts\python.exe manage.py migrate
D:\boboxyun-venv\Scripts\python.exe manage.py createadmin --username subo

:: 3) 启动（或用 .\run.cmd，它会自动优先选 D:\boboxyun-venv）
D:\boboxyun-venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

浏览器打开 <http://127.0.0.1:8000/> → 跳转到登录页 → 登录后进入文件管理。

### 排障：`Permission denied` 写不进 `D:\BoBoxCloud`

```cmd
:: 6/6 成功 = python 有写权限；D 盘失败 = python 被降权，换工作区外的 venv
D:\boboxyun-venv\Scripts\python.exe probe.py

:: 或者用 Django 命令版的自检
D:\boboxyun-venv\Scripts\python.exe manage.py selftest
```

---

## 安全设计

| 项 | 做法 |
|---|---|
| 登录保护 | 除 `/login/` 外所有视图 `@login_required`；未登录访问一律 302 到登录页 |
| 密码存储 | `bcrypt_sha256`（cost 12）单向哈希；**没有加密可逆存储、没有明文** |
| 密码不外泄 | 不回显、不写日志、不写文件；错误提示统一为"用户名或密码错误"，不泄露用户名是否存在 |
| 暴力破解 | 同一 IP+用户名 15 分钟内失败 5 次即锁定 15 分钟 |
| 会话安全 | Cookie `HttpOnly` + `SameSite=Lax`；8 小时过期；走 HTTPS 时可开 `Secure` |
| CSRF | 全部 POST 表单带 `{% csrf_token %}`，中间件强制校验 |
| 目录穿越 | 用户传入的路径先 `safe_relative()`（拒 `..`/绝对路径），再 `resolve()` 校验仍在根目录内 |
| 文件名清洗 | 去掉目录部分、控制字符、Windows 非法字符；同名自动 `(1)(2)` 不覆盖 |
| 上传体积 | 单文件默认上限 2GB（`BOBOXYUN_MAX_UPLOAD_BYTES` 可调）；>5MB 走临时文件不占内存 |
| 下载 | `FileResponse(as_attachment=True)` 强制下载，避免浏览器内联执行 |
| 删除 | 只能删文件或**空目录**，根目录禁止删除 |
| 响应头 | `X-Frame-Options: DENY`、`X-Content-Type-Options: nosniff`、`Referrer-Policy: same-origin` |

> ⚠️ 部署到公网前请务必：设 `BOBOXYUN_HTTPS=1`（开 HSTS + Secure Cookie）、
> 配好前置反向代理（Nginx/Caddy）+ 真实证书，并把 `BOBOXYUN_ALLOWED_HOSTS` 设成你的域名。

---

## 环境变量

| 变量 | 默认值 | 说明 |
|---|---|---|
| `BOBOXYUN_STORAGE_ROOT` | `D:\BoBoxCloud` | 文件存储根目录 |
| `BOBOXYUN_MAX_UPLOAD_BYTES` | `2147483648`（2GB） | 单文件上限 |
| `BOBOXYUN_DEBUG` | `0` | 1 才会输出堆栈，**生产别开** |
| `BOBOXYUN_HTTPS` | `0` | 1 = 开 HSTS/Secure Cookie/强制跳转 https |
| `BOBOXYUN_ALLOWED_HOSTS` | `127.0.0.1,localhost` | 允许的 Host，逗号分隔 |
| `BOBOXYUN_SECRET_KEY` | 自动生成到 `.secret_key` | 会话签名密钥，**别提交到仓库** |
| `BOBOXYUN_LOGIN_MAX_FAILURES` | `5` | 登录失败容忍次数 |
| `BOBOXYUN_LOGIN_LOCK_SECONDS` | `900` | 锁定时长（秒） |

---

## 目录结构

```
boboxyun/                        ← 仓库根（同时是 GitHub Pages 站点根）
├── index.html                   站点首页（GitHub Pages）
├── README.md                    项目 README
├── CNAME.pending                域名绑定（等 DNS 生效后改名 CNAME）
├── .nojekyll                    跳过 Jekyll
│
├── manage.py                    Django 入口
├── requirements.txt
├── run.ps1                      启动脚本
├── SERVER.md                    本文档
├── boboxyun/                    项目配置
│   ├── settings.py              安全默认值都在这
│   ├── urls.py
│   ├── wsgi.py / asgi.py
├── files/                       文件管理应用
│   ├── storage.py               路径安全 + 目录列举 + 文件名清洗
│   ├── throttle.py              登录失败限速
│   ├── views.py                 登录/列表/上传/下载/删除/建目录
│   ├── urls.py
│   ├── management/commands/createadmin.py
│   └── tests/test_app.py        24 个用例（含安全用例）
└── templates/
    ├── base.html / login.html
    └── files/list.html
```

---

## 跑测试

```powershell
.\.venv\Scripts\python.exe manage.py test files -v 2
```

覆盖：未登录拦截、密码哈希、登录限速、目录穿越（路径 + 文件名两个入口）、
上传落盘、重名不覆盖、下载附件头、删除权限、CSRF 强制校验。

---

## 下一步（M2 规划）

- [ ] 分片上传 / 断点续传（大文件体验）
- [ ] 外链分享（有效期 + 访问密码）
- [ ] 多用户与目录级权限
- [ ] S3 兼容对象存储后端
- [ ] Docker 镜像与一键部署
