@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "PORT=8765"
set "URL=http://127.0.0.1:%PORT%"

python -c "import socket,sys; s=socket.socket(); s.settimeout(0.5); r=s.connect_ex(('127.0.0.1',8765)); s.close(); sys.exit(0 if r==0 else 1)"
if errorlevel 1 (
    start "" pythonw.exe "%~dp0server.py"
    python -c "import socket,time,sys; [sys.exit(0) if (lambda s:(r:=s.connect_ex(('127.0.0.1',8765)),s.close(),r)[2])(socket.socket())==0 else time.sleep(0.25) for _ in range(20)]"
)

start "" "%URL%"
endlocal
