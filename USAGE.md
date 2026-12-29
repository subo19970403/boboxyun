# boboxyun 使用指导

> 自托管云文件管理系统 · 本地运行手册
> 更新日期：2026-12-27

---

## 0. 一页速查（最常用的就这几条）

```cmd
cd /d C:\Users\小苏\Desktop\deepcode\boboxyun

svc-start.cmd      :: 后台启动服务（关窗口也不停）
svc-status.cmd     :: 看服务在不在跑
svc-stop.cmd       :: 停止 / 杀死服务
```

浏览器打开 **<http://127.0.0.1:8000/>** → 会跳到登录页 → 登录后管理文件。

上传的文件直接跑到 **`D:\BoBoxCloud\`**。

| 项目 | 值 |
|---|---|
| 登录地址 | <http://127.0.0.1:8000/> |
| 管理员账号 | `subo`（密码是创建时你自己设的） |
| 存储根目录 | `D:\BoBoxCloud` |
| 虚拟环境 | `D:\boboxyun-venv`（**必须放工作区外**，原因见 §7.3） |
| 日志 | `logs\server-8000.err.log` |

---

## 1. 环境与目录

### 1.1 目录结构

```
C:\Users\小苏\Desktop\deepcode\boboxyun\      ← 仓库根（同时是 GitHub Pages 站点根）
├── index.html              站点主页（GitHub Pages 发布）
├── README.md               项目 README
├── SERVER.md               服务端设计与安全说明
├── USAGE.md                ← 本文档
├── CNAME.pending           域名绑定（DNS 生效后改名 CNAME）
├── .nojekyll               跳过 Jekyll
│
├── manage.py               Django 入口
├── requirements.txt        Django 5.0.6 + bcrypt 4.1.3
├── svc-start.cmd           ★ 后台启动服务
├── svc-status.cmd          ★ 查看状态
├── svc-stop.cmd            ★ 停止服务
├── run.cmd                 前台启动（调试用，直接看输出）
├── tunnel.cmd              cloudflared 公网隧道
├── tunnel-ssh.cmd          SSH 公网隧道（serveo / localhost.run / pinggy）
├── probe.py                写权限探针（诊断用）
│
├── boboxyun\               项目配置（settings / urls / wsgi / asgi）
├── files\                  文件管理应用
│   ├── storage.py              路径安全 + 文件名清洗 + 目录列举
│   ├── throttle.py             登录失败限速
│   ├── views.py                登录 / 列表 / 上传 / 下载 / 删除 / 建目录
│   ├── management\commands\    createadmin（建管理员）、selftest（自检）
│   └── tests\test_app.py       30 个测试用例
├── templates\              base.html / login.html / files/list.html
└── logs\                   运行日志与 pid（已被 .gitignore 忽略）
```

### 1.2 环境要求

| 项 | 要求 |
|---|---|
| Python | 3.11.9（在 `D:\softwaresetup\python`） |
| 虚拟环境 | `D:\boboxyun-venv`（已建好，装好依赖） |
| 端口 | 8000（可改，见 §3.3） |
| 磁盘 | `D:\BoBoxCloud` 所在盘要可写 |

---

## 2. 首次初始化（已经做过，重装时才需要）

> 如果 `D:\boboxyun-venv` 已存在，跳过本节。

```cmd
cd /d C:\Users\小苏\Desktop\deepcode\boboxyun

:: ① 建虚拟环境（注意：放在工作区外面！）
D:\softwaresetup\python\python.exe -m venv D:\boboxyun-venv

:: ② 装依赖（阿里云镜像，国内快）
D:\boboxyun-venv\Scripts\python.exe -m pip install -r requirements.txt ^
    -i https://mirrors.aliyun.com/pypi/simple

:: ③ 建数据库（SQLite）
D:\boboxyun-venv\Scripts\python.exe manage.py migrate

:: ④ 建管理员账号（密码交互输入，不回显、不落日志）
D:\boboxyun-venv\Scripts\python.exe manage.py createadmin --username subo
```

### 忘记密码 / 改密码 / 加账号

```cmd
D:\boboxyun-venv\Scripts\python.exe manage.py createadmin --username subo
```

同一个命令会**重置**已存在账号的密码（幂等）。

---

## 3. 启动与停止

### 3.1 后台运行（推荐）

```cmd
cd /d C:\Users\小苏\Desktop\deepcode\boboxyun
svc-start.cmd
```

输出示例：

```
Starting boboxyun in background ...
  python : D:\boboxyun-venv\Scripts\python.exe
  storage: D:\BoBoxCloud
  url    : http://127.0.0.1:8000

[OK] running  PID=21464  URL=http://127.0.0.1:8000
[OK] logs     C:\Users\小苏\Desktop\deepcode\boboxyun\logs\server-8000.out.log
[i]  stop    svc-stop.cmd 8000
```

- **关掉 cmd 窗口，服务也不会停**（后台独立进程）
- PID 记在 `logs\server-8000.pid`
- 重复执行 `svc-start.cmd` 不会重复启动（会提示 already running）

### 3.2 查看 / 停止

```cmd
svc-status.cmd      :: 进程在不在、端口通不通、错误日志最后 5 行
svc-stop.cmd        :: 按 PID 杀；找不到 PID 时按端口兜底查杀
```

### 3.3 换端口

```cmd
svc-start.cmd 9000
svc-status.cmd 9000
svc-stop.cmd 9000
```

> 三个脚本的端口参数要一致；日志和 pid 文件按端口名区分（`server-9000.*`）。

### 3.4 前台运行（调试时看实时输出）

```cmd
run.cmd
```

会一直在前台跑，**关窗口服务就停**。适合看请求日志。

### 3.5 服务脚本怎么找 Python

按顺序找第一个存在的：

1. `D:\boboxyun-venv\Scripts\python.exe` ← 正常会用这个
2. `boboxyun\.venv\Scripts\python.exe`
3. 系统 `python`

---

## 4. 功能使用

### 4.1 登录

打开 <http://127.0.0.1:8000/> → 自动跳到 `/login/` → 输入用户名 `subo` 和密码。

- **没有注册入口**（账号只能在服务器上用 `createadmin` 建）
- 密码错误会提示"用户名或密码错误"
- **同一 IP 连续失败 5 次会锁定 15 分钟**（防爆破）

### 4.2 上传

1. 登录进入 `/files/`（根目录）
2. 点「选择文件」→ 选一个或多个文件 → 点「上传到此处」
3. 文件会**直接写进 `D:\BoBoxCloud\`**

> ⚠️ 单文件默认上限 **2GB**（`BOBOXYUN_MAX_UPLOAD_BYTES` 可调）。

### 4.3 下载 / 查看列表

- 列表显示：名称、大小、修改时间
- 点「下载」→ 以附件形式下载，文件名不变
- 点目录名可进入子目录，顶部面包屑可回到上层

### 4.4 新建目录

在文件页的「新目录名」框输入名字 → 点「新建目录」。

### 4.5 删除

- 文件：点「删除」，确认即可
- **目录：只能删空的**（非空会报 409）
- 根目录不允许删除

### 4.6 退出登录

右上角「退出登录」。

### 4.7 关于同名文件

重复上传同名文件**不会覆盖**，会自动变成：

```
报告.txt
报告 (1).txt
报告 (2).txt
```

---

## 5. 环境变量

| 变量 | 默认值 | 说明 |
|---|---|---|
| `BOBOXYUN_STORAGE_ROOT` | `D:\BoBoxCloud` | 文件存储根目录 |
| `BOBOXYUN_MAX_UPLOAD_BYTES` | `2147483648`（2GB） | 单文件上限 |
| `BOBOXYUN_DEBUG` | `0` | 1 才输出堆栈，**生产别开** |
| `BOBOXYUN_HTTPS` | `0` | 1 = HSTS + Secure Cookie + 强制 https |
| `BOBOXYUN_ALLOWED_HOSTS` | `127.0.0.1,localhost` | 允许的 Host，逗号分隔（隧道需加域名） |
| `BOBOXYUN_CSRF_TRUSTED_ORIGINS` | 空 | 反向代理/隧道时的 Origin 白名单 |
| `BOBOXYUN_TRUST_PROXY` | `0` | 1 = 信任 `X-Forwarded-Proto` |
| `BOBOXYUN_SECRET_KEY` | 自动生成到 `.secret_key` | 会话签名密钥，**别提交** |
| `BOBOXYUN_LOGIN_MAX_FAILURES` | `5` | 登录失败容忍次数 |
| `BOBOXYUN_LOGIN_LOCK_SECONDS` | `900` | 锁定时长（秒） |

改存储目录的临时做法：

```cmd
set BOBOXYUN_STORAGE_ROOT=E:\MyFiles
svc-start.cmd
```

---

## 6. 公网访问（临时演示用）

> ⚠️ **仅用于临时演示或验证**。要长期对外，需要真服务器 + 域名。

### 6.1 三条隧道方案对比

| 方案 | 命令 | 特点 |
|---|---|---|
| **serveo**（SSH） | `tunnel-ssh.cmd serveo` | 免密码、可用；**匿名隧道只有 10 分钟寿命** |
| **localhost.run**（SSH） | `tunnel-ssh.cmd` | 可用，但免费版**每个请求延迟约 60 秒** |
| **pinggy**（SSH/443） | `tunnel-ssh.cmd pinggy` | 需要交互式认证（回车过），免费版有时限 |
| cloudflared | `tunnel.cmd` | 需先装：`winget install --id Cloudflare.cloudflared -e`；匿名隧道常被 **429 限流** |

### 6.2 用法（以 serveo 为例）

```cmd
cd /d C:\Users\小苏\Desktop\deepcode\boboxyun
tunnel-ssh.cmd serveo
```

输出：

```
Forwarding HTTP traffic from https://xxxx-111-18-197-215.serveousercontent.com
```

**复制这个 https 地址，用手机流量打开**（必须用脚本新打出来的那个，每次都不一样）。

> **窗口不能关**（Ctrl+C 停隧道，服务仍在后台跑）。
> 隧道到期或窗口关闭后，旧地址再打开会显示"没有连接任何隧道"。

### 6.3 隧道模式做了什么

`tunnel-ssh.cmd` 会自动设好：

- `BOBOXYUN_ALLOWED_HOSTS` 加入 `*.serveousercontent.com` 等域名
- `BOBOXYUN_CSRF_TRUSTED_ORIGINS` 加入 `https://*.serveousercontent.com` 等
- `BOBOXYUN_TRUST_PROXY=1`
- 然后 `svc-stop` → `svc-start` 让新环境变量生效 → 建 ssh 隧道

### 6.4 ⚠️ 隧道下传大文件会失败

**serveo 匿名隧道 10 分钟到期**，3.5MB 以上的文件传到一半隧道断开 →
Django 解析不到完整 multipart → 提示"上传中断"。

**大文件请用本地地址 `http://127.0.0.1:8000` 上传。**

想延长 serveo 隧道寿命：去 <https://console.serveo.net/ssh/keys> 注册账号并添加 SSH 公钥。

### 6.5 安全提醒

隧道一开，**任何人拿到地址都能尝试登录**：

- 密码要够强（≥10 位，别用生日/手机号）
- 用完 **Ctrl+C 关掉隧道**（或直接 `svc-stop.cmd`）
- 长期对外必须上 HTTPS + 正式服务器

---

## 7. 排障手册

### 7.1 `ERR_CONNECTION_REFUSED`（127.0.0.1 拒绝连接）

**服务没起来**。检查：

```cmd
svc-status.cmd
```

没在跑就 `svc-start.cmd`。若启动失败，看：

```cmd
type logs\server-8000.err.log
```

### 7.2 `无法加载文件 run.ps1 … 未对文件进行数字签名`

PowerShell 执行策略是 **AllSigned**，不让跑本地 `.ps1`。

**解决：用 `.cmd` 脚本**（不受执行策略限制）：

```cmd
svc-start.cmd
```

或临时绕过：`powershell -ExecutionPolicy Bypass -File .\run.ps1`

### 7.3 ⚠️ `写入失败：Permission denied`（最常见的一个坑）

**现象**：cmd / PowerShell 能写 `D:\BoBoxCloud`，但 Python 一写就
`PermissionError: [Errno 13] Permission denied`。

**原因**：本项目的工作区（`deepcode\boboxyun`）在 DSH 沙箱下，
**沙箱按可执行文件路径降权**——工作区内的 python 只能写工作区。

**解决**：虚拟环境必须放在**工作区外面**（本项目用 `D:\boboxyun-venv`）。

验证一下：

```cmd
D:\boboxyun-venv\Scripts\python.exe probe.py
```

**应该 6/6 全部 `[成功]`**。

> 或者用 Django 自带的自检：
> `D:\boboxyun-venv\Scripts\python.exe manage.py selftest`

### 7.4 `Forbidden (CSRF token from POST incorrect.)`

**不是你被黑了**。是提交了"过期 token"的表单：

- 登录成功后按**浏览器后退**再点提交（Django 登录时会轮换 CSRF cookie）
- 同时开了两个登录页，后提交的那个用的是旧 token
- 会话过期后点旧页面的提交按钮

**解决**：**刷新登录页**重新输入即可（刷新会拿到新 token）。

### 7.5 `Broken pipe from ('127.0.0.1', ...)`

隧道层面的正常现象——客户端中途断开（隧道到期、浏览器刷新）。不影响功能。

### 7.6 `上传中断：服务端收到了 N 字节的请求体，但没有解析出完整文件`

上传的 body 没传完（网络/隧道断了）。按 §6.4 用 `127.0.0.1:8000` 重试。

判断看日志：

```cmd
type logs\server-8000.err.log | findstr /i upload
```

| 日志 | 含义 |
|---|---|
| `upload request: ... files=N field_names=['file']` | 请求到服务端了 |
| `upload file: name='...' size=3670016` | 拿到文件对象了 |
| `upload saved: '...' -> D:\BoBoxCloud\... (3670016 bytes)` | **成功落盘** |
| `upload INCOMPLETE: ... wrote X of 3670016 bytes` | **只写了一半**（传输被中断） |
| `upload rejected: no file field` | 请求到了但没有文件（上游断开） |

### 7.7 上传后 `D:\BoBoxCloud` 里找不到文件

看上面 `findstr /i upload` 的输出。如果 `upload saved` 有、文件不在，
检查 `BOBOXYUN_STORAGE_ROOT` 有没有被改过：

```cmd
svc-status.cmd
```

### 7.8 `DisallowedHost` / `400 Bad Request`

Host 不在 `ALLOWED_HOSTS`。本地访问用 `127.0.0.1` 或 `localhost` 就行；
走隧道时用 `tunnel-ssh.cmd` / `tunnel.cmd` 启动（它们会自动加白名单）。

### 7.9 端口被占用

```cmd
netstat -ano | findstr :8000
taskkill /PID <那个PID> /F
svc-stop.cmd          :: 也可以直接让它兜底清理
```

### 7.10 域名相关（`boboxyun.is-a.dev`）

- 当前状态：`is-a.dev` PR #68063 已全绿，**等维护者审核**
- 审核通过后要做三步：
  1. `git mv CNAME.pending CNAME` 并 commit + push
  2. `Settings → Pages → Custom domain` 填 `boboxyun.is-a.dev`
  3. 等绿色对勾 → 勾 **Enforce HTTPS**
- 详细流程见 `deepcode\域名跟进清单.md`

---

## 8. 日志与诊断

```cmd
:: 访问日志 + 上传诊断日志（Django 写到 stderr）
type logs\server-8000.err.log

:: 只看上传相关的
type logs\server-8000.err.log | findstr /i upload

:: 服务标准输出（Django 启动信息）
type logs\server-8000.out.log

:: 尾随查看
powershell -c "Get-Content 'logs\server-8000.err.log' -Tail 20 -Wait"
```

`logs\` 已在 `.gitignore` 里，不会提交到仓库。

---

## 9. 测试

```cmd
cd /d C:\Users\小苏\Desktop\deepcode\boboxyun
D:\boboxyun-venv\Scripts\python.exe manage.py test files
```

30 个用例，覆盖：未登录拦截、密码哈希、登录限速、目录穿越、上传落盘、
同名不覆盖、下载附件头、删除权限、CSRF 强制校验。

也可以跑存储根目录自检：

```cmd
D:\boboxyun-venv\Scripts\python.exe manage.py selftest
```

---

## 10. 常见任务速查表

| 我想… | 命令 / 操作 |
|---|---|
| 启动服务 | `svc-start.cmd` |
| 停止服务 | `svc-stop.cmd` |
| 看状态 | `svc-status.cmd` |
| 前台跑（调试） | `run.cmd` |
| 换端口 | `svc-start.cmd 9000` |
| 重设密码 | `D:\boboxyun-venv\Scripts\python.exe manage.py createadmin --username subo` |
| 改存储目录 | `set BOBOXYUN_STORAGE_ROOT=E:\xxx` 然后 `svc-start.cmd` |
| 看上传有没有成功 | `type logs\server-8000.err.log \| findstr /i upload` |
| 检查写权限 | `D:\boboxyun-venv\Scripts\python.exe probe.py` |
| 跑测试 | `D:\boboxyun-venv\Scripts\python.exe manage.py test files` |
| 临时对外 | `tunnel-ssh.cmd serveo`（10 分钟寿命） |
| 关掉隧道 | 隧道窗口 Ctrl+C |

---

## 11. 安全须知（重要）

- **密码只存 bcrypt 单向哈希**，数据库里没有明文；页面/日志里也搜不到密码
- **`.secret_key`、`db.sqlite3`、`logs\` 已被 `.gitignore` 忽略**
  —— 这个仓库是 **Public**，**千万别 `git add -f` 提交它们**
- 单管理员、无注册入口；账号只能在服务器上创建
- 登录失败 5 次锁 15 分钟；所有 POST 有 CSRF 校验
- 目录穿越被拦（`../`、绝对路径一律拒绝）
- 浏览器访问走 `127.0.0.1` 时是明文 HTTP（本机无妨）；
  **外网访问必须走 HTTPS**（隧道自带，或自己配反向代理）
- 长期对外前，请设 `BOBOXYUN_HTTPS=1` 并配好真实证书
