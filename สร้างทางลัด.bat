@echo off
chcp 65001 >nul
title สร้างทางลัดโปรแกรม

cd /d "%~dp0"

echo ================================================
echo   กำลังสร้างทางลัดพร้อมไอคอนโลโก้
echo ================================================
echo.

cscript //nologo create_shortcut.vbs

echo.
echo ใช้ไฟล์ "Speech-to-Text.lnk" เพื่อเปิดโปรแกรม
echo (จะแสดงไอคอนโลโก้จาก app_icon.ico ชัดเจน)
echo.
echo หากต้องการสร้างบน Desktop ด้วย ให้แก้ VBS หรือใช้ทางลัดด้วยมือ
echo.
pause
