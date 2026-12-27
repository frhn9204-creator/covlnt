@echo off
cd /d "D:\open claw\workspace\radio-ghost\backend"
"C:\Users\farha\AppData\Local\Programs\Python\Python312\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
