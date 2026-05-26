# 🛡️ Smart Backup Tool

## 📌 Overview
Smart Backup Tool is a Python-based desktop application built using Tkinter. It helps users securely back up files and folders into encrypted ZIP files and restore them whenever needed. It also supports scheduled automatic backups.

---

## ✨ Features
- Backup full folders or selected files
- AES-256 encrypted ZIP backup (password protected)
- Restore encrypted backups
- Scheduled automatic backups (time interval based)
- Progress bar for backup and restore
- Backup history tracking
- Light/Dark theme toggle
- Logging system (backup_logs.txt)

---

## 🛠️ Tech Stack
- Python
- Tkinter (GUI)
- pyzipper (AES encryption ZIP)
- zipfile module
- threading
- logging

---

## 🚀 How to Run

### 1. Install requirements
```bash
pip install pyzipper
