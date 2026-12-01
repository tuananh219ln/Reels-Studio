# Lets the Reels Studio Chrome extension use the Whisper installed on this computer ("Whisper" in "Clone video").
#
#   powershell -ExecutionPolicy Bypass -File api\scripts\install-whisper-host.ps1 -WhisperDir E:\whisper
#
# The Whisper folder holds a Python venv in .venv with openai-whisper, torch and yt-dlp; FFmpeg must be installed
# (winget install Gyan.FFmpeg). The script copies whisper_host.py into <WhisperDir>\reels-host and registers it with
# Chrome for the team's extension only, for this Windows user. Run it again after whisper_host.py changes.
param(
    [string]$WhisperDir = "E:\whisper",
    [string]$Model = "small"
)
$ErrorActionPreference = "Stop"
$name = "xyz.quangdang.reels_whisper"
$extension = "chrome-extension://ncnafhaoejkcbljpkomboinfnmkgolph/"

$WhisperDir = (Resolve-Path $WhisperDir).Path
$python = Join-Path $WhisperDir ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Không thấy $python : hãy trỏ -WhisperDir vào thư mục đã cài Whisper" }
& $python -c "import whisper, torch, yt_dlp"
if ($LASTEXITCODE -ne 0) { throw "Thư mục Whisper thiếu openai-whisper, torch hoặc yt-dlp" }

$ffmpeg = (Get-Command ffmpeg -ErrorAction SilentlyContinue).Source
if (-not $ffmpeg) {
    $ffmpeg = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Filter ffmpeg.exe -Recurse -ErrorAction SilentlyContinue |
        Select-Object -First 1 -ExpandProperty FullName
}
if (-not $ffmpeg) { throw "Không tìm thấy FFmpeg: chạy 'winget install Gyan.FFmpeg' rồi mở lại PowerShell" }

$folder = Join-Path $WhisperDir "reels-host"
New-Item -ItemType Directory -Force $folder | Out-Null
Copy-Item (Join-Path $PSScriptRoot "whisper_host.py") $folder -Force

$launcher = Join-Path $folder "whisper_host.bat"
$lines = @(
    "@echo off",
    "set PYTHONUTF8=1",
    "set `"PATH=$(Split-Path -Parent $ffmpeg);%PATH%`"",
    "`"$python`" -u `"$(Join-Path $folder 'whisper_host.py')`" `"$WhisperDir`" $Model"
)
Set-Content -Path $launcher -Value $lines -Encoding Default

$manifest = Join-Path $folder "$name.json"
$json = @{
    name            = $name
    description     = "Reels Studio: Whisper"
    path            = $launcher
    type            = "stdio"
    allowed_origins = @($extension)
} | ConvertTo-Json
# Chrome refuses a manifest that starts with a byte order mark, which Set-Content -Encoding UTF8 writes.
[System.IO.File]::WriteAllText($manifest, $json, (New-Object System.Text.UTF8Encoding($false)))

$key = "HKCU:\Software\Google\Chrome\NativeMessagingHosts\$name"
New-Item -Path $key -Force | Out-Null
Set-ItemProperty -Path $key -Name "(Default)" -Value $manifest

Write-Host "Xong. Vào chrome://extensions, bấm tải lại tiện ích Reels Studio, rồi tải lại trang Reels Studio."
