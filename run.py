"""Chạy cả API và Streamlit bằng đúng Python đang sử dụng."""
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def main():
    # Không dùng nhầm một API cũ đang nghe cổng 8000.
    import socket
    with socket.socket() as sock:
        if sock.connect_ex(('127.0.0.1',8000))==0:
            print('Cổng 8000 đang được sử dụng. Dừng API cũ hoặc chạy riêng Streamlit theo README.'); return 1
    api=subprocess.Popen([sys.executable,'-m','uvicorn','fintrack.api:app','--host','127.0.0.1','--port','8000'],cwd=ROOT)
    web=None
    try:
        for _ in range(60):
            if api.poll() is not None: raise RuntimeError('API không khởi động được. Xem lỗi phía trên.')
            try:
                with urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=1) as res:
                    if res.status==200: break
            except OSError: time.sleep(.25)
        else: raise RuntimeError('API chưa sẵn sàng.')
        web=subprocess.Popen([sys.executable,'-m','streamlit','run','app.py','--server.address','127.0.0.1'],cwd=ROOT)
        return web.wait()
    except KeyboardInterrupt: print('\nĐang dừng ứng dụng...'); return 0
    finally:
        for p in (web,api):
            if p is not None and p.poll() is None:
                p.terminate()
                try: p.wait(timeout=5)
                except subprocess.TimeoutExpired: p.kill(); p.wait()

if __name__=='__main__': sys.exit(main())
