# 🎙️ SpeechToText — พูดแปลงเป็นข้อความ

> โปรแกรมแปลงเสียงพูดเป็นข้อความภาษาไทย + แคปหน้าจอในหน้าต่างเดียว

[![Python](https://img.shields.io/badge/Python-3.8+-blue?logo=python&logoColor=white)](https://python.org)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D4?logo=windows&logoColor=white)](https://windows.com)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## 📸 ฟีเจอร์หลัก

### 🎤 Speech-to-Text
- **พูดต่อเนื่อง** — ระบบจะแปลงเสียงอัตโนมัติทุกประโยค
- **5 ภาษา** — ไทย 🇹🇭 / English 🇺🇸 / 日本語 🇯🇵 / 한국어 🇰🇷 / 中文 🇨🇳
- **API Retry + Fallback** — ลองซ้ำอัตโนมัติ ไม่ต้องกลัว error
- **Confidence Score** — แสดงความมั่นใจของผลลัพธ์

### 📷 Screen Capture
- **Ctrl+Alt+S** — แคปหน้าจอ เลือกพื้นที่ได้เลย
- วางรูปจาก Clipboard / คัดลอก / บันทึกอัตโนมัติ

### 🧠 Thai Word Prediction
- **แก้คำผิดหลังพูด** — แนะนำคำที่ Google Speech มักจำผิด แล้วกดแก้ได้เลย
- **Autocomplete** — พิมพ์ภาษาไทย 2 ตัวอักษร ระบบจะเดาคำให้เลือก

### 📊 Waveform Visualization
- **Gradient background** — แสดงคลื่นเสียงแบบ mirrored (บน + ล่าง)
- **RMS Level Bar** — แถบระดับเสียงสีเปลี่ยนตามความดัง

### 🌙 Dark Mode
- กดปุ่ม 🌙/☀️ ที่แถบปุ่มด้านล่างเพื่อสลับธีม

### 🕘 HTML History Viewer
- กดปุ่ม "ประวัติ" เปิดในเบราว์เซอร์
- **แก้ไข** / **ลบ** / **เพิ่ม** / **คัดลอกข้อความ** ได้เลย

---

## 🚀 วิธีติดตั้ง

### 1. ติดตั้ง Python
ดาวน์โหลด Python 3.8+ จาก [python.org](https://python.org)

### 2. ติดตั้ง Dependencies
```bash
pip install pillow pywin32 keyboard sounddevice numpy
```

### 3. รันโปรแกรม
```bash
python SpeechToTextWindow.py
```

หรือดับเบิลคลิก `SpeechToText.bat`

---

## ⌨️ คีย์ลัด

| คีย์ | ฟังก์ชัน |
|------|----------|
| `Ctrl+Alt+S` | แคปหน้าจอ |
| `Ctrl+C` | คัดลอกข้อความ |
| `Ctrl+V` | วางข้อความ |
| `Ctrl+S` | บันทึกไฟล์ |
| `Ctrl+O` | เปิดไฟล์ |
| `Ctrl+F` | ค้นหา |
| `Ctrl+Z` | เลิกทำ |
| `Ctrl+Y` | ทำซ้ำ |

---

## 📁 โครงสร้างไฟล์

```
SpeechToText/
├── SpeechToTextWindow.py   # โค้ดหลัก (~3,100 บรรทัด)
├── app_icon.ico            # ไอคอนโปรแกรม (ICO)
├── app_icon.png            # ไอคอนโปรแกรม (PNG)
├── mic_icon.png            # ไอคอนไมค์
├── mic_icon_listen.png     # ไอคอนไมค์ (ตอนฟัง)
├── wave_icon.png           # ไอคอนคลื่นเสียง
├── SpeechToText.bat        # สคริปต์เปิดโปรแกรม
├── show_splash.py          # Splash screen (Python)
├── show_splash.ps1         # Splash screen (PowerShell)
├── create_shortcut.vbs     # สร้างทางลัด
├── settings.json           # ตั้งค่า (ไม่ได้ track)
└── README.md
```

---

## 🛠️ เทคโนโลยีที่ใช้

| เทคโนโลยี | ใช้ทำอะไร |
|-----------|----------|
| **Python** | ภาษาหลัก |
| **Tkinter** | GUI framework |
| **Pillow (PIL)** | สร้างไอคอน + gradient backgrounds |
| **sounddevice** | อัดเสียงจากไมค์ |
| **NumPy** | ประมวลผลสัญญาณเสียง |
| **Google Speech API v2** | แปลงเสียงเป็นข้อความ |
| **keyboard** | Hotkey support |
| **pywin32** | Clipboard image support |
| **HTTP Server** | หน้าประวัติแบบ HTML |

---

## 📝 วิธีใช้งาน

### 🔹 เริ่มฟังเสียง
1. เลือกไมค์จาก dropdown ด้านบน
2. กดปุ่ม **"🎙️ เริ่มฟังต่อเนื่อง"**
3. พูดใส่ไมค์ ระบบจะแปลงเสียงให้อัตโนมัติ
4. กดปุ่ม **"⏹ หยุดฟัง"** เมื่อต้องการหยุด

### 🔹 แคปหน้าจอ
1. กด **Ctrl+Alt+S** หรือปุ่ม **"📷 แคปหน้าจอ"**
2. ลากเมาส์เลือกพื้นที่
3. รูปจะถูกคัดลอกเข้า Clipboard อัตโนมัติ

### 🔹 บันทึกข้อความ
- กด **Ctrl+S** หรือปุ่ม **"💾 บันทึก"**
- กด **"📝 บันทึกเป็น..."** เพื่อเลือกชื่อไฟล์

### 🔹 ดูประวัติ
- กดปุ่ม **"🕘 ประวัติ"** จะเปิดในเบราว์เซอร์
- กด **"📋 คัดลอก"** เพื่อคัดลอกข้อความ
- กด **"✏️ แก้ไข"** เพื่อแก้ไขข้อความ
- กด **"🗑️ ลบ"** เพื่อลบรายการ

### 🔹 สลับธีม
- กดปุ่ม **🌙** ที่แถบปุ่มด้านล่างเพื่อสลับ Dark Mode

---

## 📄 License

MIT License — ใช้ได้ฟรี แก้ไขได้ แจกจ่ายได้

---

> สร้างด้วย ❤️ โดย [ponsatornsam](https://github.com/ponsatornsam) + [Codebuff](https://codebuff.com) 🤖
