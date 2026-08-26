@echo off
chcp 65001 >nul
title 🎙️ Speech-to-Text (ภาษาไทย)

cd /d "%~dp0"

:: ============================================
::  LOGO / แบนเนอร์สวย ๆ (ใช้ Unicode)
:: ============================================
echo.
echo ╔════════════════════════════════════════════════════════════╗
echo ║                                                            ║
echo ║               █████                                            ║
echo ║             █████████                                          ║
echo ║            ███     ███     🎙️  SPEECH TO TEXT                  ║
echo ║            ███     ███                                          ║
echo ║             █████████       ภาษาไทย • Continuous + Waveform    ║
echo ║               █████                                            ║
echo ║                  │                                               ║
echo ║                 ╱│╲                                              ║
echo ║                                                            ║
echo ║     Screen Capture + พูดแปลงเป็นข้อความอัตโนมัติ             ║
echo ║                                                            ║
echo ╚════════════════════════════════════════════════════════════╝
echo.
echo   โลโก้ : app_icon.png (ใช้เป็นรูปใน Splash ด้วย)
echo   ไอคอน : app_icon.ico
powershell -NoProfile -Command "Write-Host '   กำลังเปิดโปรแกรม...' -ForegroundColor Cyan"
echo.

:: แสดงรูปโลโก้ app_icon.png เป็น Splash สั้น ๆ (ใช้ Python)
python "show_splash.py"

echo   Splash โลโก้แสดงจาก app_icon.png แล้ว
echo.

:: ตรวจสอบว่า python ติดตั้งหรือไม่
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] ไม่พบ Python ในระบบ
    echo กรุณาติดตั้ง Python ก่อน แล้วเลือก "Add Python to PATH"
    echo.
    pause
    exit /b
)

:: ใช้ pythonw เพื่อซ่อนหน้าต่างคอนโซล (เหมาะกับโปรแกรม GUI)
where pythonw >nul 2>nul
if %errorlevel% == 0 (
    start "" pythonw "SpeechToTextWindow.py"
) else (
    python "SpeechToTextWindow.py"
)

exit /b 0
