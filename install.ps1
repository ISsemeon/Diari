# Установка «Дневника»: Python, библиотеки, Whisper, ffmpeg, ярлык на рабочем столе.
$ErrorActionPreference = 'Continue'
$root = $PSScriptRoot
Set-Location $root

if ($root -match '[^\x00-\x7F]' -or $root -match ' ') {
    Write-Host "Папка программы: $root" -ForegroundColor Yellow
    Write-Host "Лучше положить её в путь без русских букв и пробелов, например C:\voice_diary" -ForegroundColor Yellow
    if ((Read-Host "Продолжить всё равно? [y/N]") -ne 'y') { exit 1 }
}

function Find-Python {
    foreach ($v in '3.12', '3.13', '3.11') {
        try { & py "-$v" -c "import sys" 2>$null; if ($LASTEXITCODE -eq 0) { return @('py', "-$v") } } catch {}
    }
    try {
        & python -c "import sys; sys.exit(0 if (3,11) <= sys.version_info[:2] <= (3,13) else 1)" 2>$null
        if ($LASTEXITCODE -eq 0) { return @('python', '-I') }
    } catch {}
    return $null
}

Write-Host "1/5 Проверяю Python 3.12…"
$py = Find-Python
if (-not $py) {
    Write-Host "    Python не найден, ставлю через winget…"
    try { winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements } catch {}
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'User') + ';' + [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $py = Find-Python
    if (-not $py) {
        Write-Host "Не получилось поставить Python. Поставь вручную Python 3.12 с python.org (галочка 'Add to PATH') и запусти install.bat ещё раз." -ForegroundColor Red
        exit 1
    }
}

Write-Host "2/5 Создаю окружение…"
if (-not (Test-Path .venv)) { & $py[0] $py[1] -m venv .venv }
$vpy = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $vpy)) { Write-Host "Не удалось создать окружение" -ForegroundColor Red; exit 1 }
& $vpy -m pip install --upgrade pip -q

Write-Host "3/5 Ставлю torch (это самое долгое)…"
$gpu = $null -ne (Get-Command nvidia-smi -ErrorAction SilentlyContinue)
if ($gpu) {
    Write-Host "    найдена видеокарта NVIDIA — версия с ускорением (~2.5 ГБ)"
    & $vpy -m pip install torch --index-url https://download.pytorch.org/whl/cu128
} else {
    Write-Host "    видеокарты NVIDIA нет — версия для процессора"
    & $vpy -m pip install torch --index-url https://download.pytorch.org/whl/cpu
}
if ($LASTEXITCODE -ne 0) { Write-Host "Ошибка установки torch" -ForegroundColor Red; exit 1 }

Write-Host "4/5 Ставлю Whisper, Telegram-клиент, ffmpeg…"
& $vpy -m pip install openai-whisper telethon keyring imageio-ffmpeg qrcode
if ($LASTEXITCODE -ne 0) { Write-Host "Ошибка установки библиотек" -ForegroundColor Red; exit 1 }
& $vpy -c "import imageio_ffmpeg, shutil, sys, os; shutil.copy(imageio_ffmpeg.get_ffmpeg_exe(), os.path.join(os.path.dirname(sys.executable), 'ffmpeg.exe'))"

Write-Host "5/5 Скачиваю модель распознавания (~1.5 ГБ, один раз)…"
& $vpy -c "import whisper; whisper.load_model('turbo', device='cpu')"
if ($LASTEXITCODE -ne 0) { Write-Host "Модель не скачалась (интернет?). Скачается при первом запуске." -ForegroundColor Yellow }

$desk = [Environment]::GetFolderPath('Desktop')
$sh = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $desk 'Дневник.lnk'))
$sh.TargetPath = Join-Path $root 'run.bat'
$sh.WorkingDirectory = $root
$sh.IconLocation = "$env:SystemRoot\System32\imageres.dll,109"
$sh.Save()

Write-Host ""
Write-Host "Установлено. Теперь запусти setup.bat (вход в Telegram и выбор канала)." -ForegroundColor Green
