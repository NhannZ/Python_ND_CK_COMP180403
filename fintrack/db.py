"""Kết nối và khởi tạo SQLite. Mỗi request dùng một kết nối riêng."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CATEGORIES = [
    ('Lương', 'income'), ('Trợ cấp', 'income'), ('Thu nhập khác', 'income'),
    ('Ăn uống', 'expense'), ('Nhà ở', 'expense'), ('Di chuyển', 'expense'),
    ('Mua sắm', 'expense'), ('Học tập', 'expense'), ('Sức khỏe', 'expense'),
    ('Giải trí', 'expense'), ('Hóa đơn', 'expense'), ('Khác', 'expense'),
]

def db_path():
    return Path(os.getenv('FINTRACK_DB', str(ROOT / 'data' / 'fintrack.db'))).resolve()

@contextmanager
def connect():
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def initialize():
    with connect() as conn:
        conn.executescript((ROOT / 'schema.sql').read_text(encoding='utf-8'))
        # Chỉ tạo danh mục mặc định lần đầu, không khôi phục danh mục người dùng đã xóa.
        if not conn.execute('PRAGMA user_version').fetchone()[0]:
            conn.executemany('INSERT OR IGNORE INTO categories(name,kind) VALUES (?,?)', DEFAULT_CATEGORIES)
            conn.execute('PRAGMA user_version=1')
