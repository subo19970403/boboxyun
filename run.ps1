# 启动 boboxyun 云文件管理系统
#
#   .\run.ps1               仅本机访问   http://127.0.0.1:8000
#   .\run.ps1 -Port 9000    换端口
#   .\run.ps1 -LAN          允许局域网访问（自动把本机 IP 加进 ALLOWED_HOSTS）
#
# 若提示"禁止运行脚本"，用这个方式绕过：
#   powershell -ExecutionPolicy Bypass -File .\run.ps1
#
param(
    [int]$Port = 8000,
    [switch]$LAN
)

$ErrorActionPreference = 'Stop'

# 脚本所在目录（兼容 PowerShell 5.1 与 7）
$root = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
Set-Location $root

# 优先用项目自带虚拟环境，其次系统 python
$venvPy = Join-Path $root '.venv\Scripts\python.exe'
if (Test-Path $venvPy) {
    $py = $venvPy
} else {
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if (-not $cmd) {
        Write-Host '[x] 找不到 python，也没找到 .venv\Scripts\python.exe' -ForegroundColor Red
        Write-Host '    先执行：python -m venv .venv' -ForegroundColor Yellow
        exit 1
    }
    $py = $cmd.Source
}

# 确认 Django 已装
& $py -c 'import django' 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host '[x] 当前 Python 里没有 Django。' -ForegroundColor Red
    Write-Host "    请先安装：$py -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple" -ForegroundColor Yellow
    exit 1
}

if (-not $env:BOBOXYUN_STORAGE_ROOT) {
    $env:BOBOXYUN_STORAGE_ROOT = 'D:\BoBoxCloud'
}

if ($LAN) {
    $bind = "0.0.0.0:$Port"
    $ip = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } |
        Select-Object -First 1).IPAddress
    if ($ip) {
        $env:BOBOXYUN_ALLOWED_HOSTS = (($env:BOBOXYUN_ALLOWED_HOSTS + ",$ip").Trim(','))
        Write-Host "局域网访问 : http://${ip}:$Port"
    }
} else {
    $bind = "127.0.0.1:$Port"
    Write-Host "本机访问 : http://127.0.0.1:$Port"
}

Write-Host "Python   : $py"
Write-Host "存储根目录 : $env:BOBOXYUN_STORAGE_ROOT"
Write-Host ''

& $py manage.py migrate --noinput | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host '[x] 数据库迁移失败' -ForegroundColor Red
    exit 1
}

# 检查有没有管理员账号
$hasUser = & $py manage.py shell -c "from django.contrib.auth import get_user_model; print('YES' if get_user_model().objects.exists() else 'NO')" 2>$null
if ($hasUser -notcontains 'YES') {
    Write-Host '还没建管理员账号，请另开一个终端执行：' -ForegroundColor Yellow
    Write-Host "    cd $root"
    Write-Host "    $py manage.py createadmin --username subo"
    Write-Host ''
}

Write-Host '按 Ctrl+C 停止服务。' -ForegroundColor DarkGray
& $py manage.py runserver $bind
