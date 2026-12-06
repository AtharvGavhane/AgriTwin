"""Import the stopped Windows SQLite database once, never overwrite live data."""
import os
import sqlite3
from pathlib import Path

source = Path('/legacy/agritwin.db')
target = Path('/data/agritwin.db')
temp = target.with_name('agritwin.db.importing')
if target.exists():
    print('Persistent Docker database already exists; import skipped.')
else:
    if not source.is_file():
        raise SystemExit('Original backend/agritwin.db not found. Import stopped.')
    temp.unlink(missing_ok=True)
    try:
        with sqlite3.connect(source.as_uri() + '?mode=ro', uri=True) as src:
            with sqlite3.connect(temp) as dst:
                src.backup(dst)
                if dst.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                    raise RuntimeError('Database integrity check failed.')
                count = dst.execute('SELECT COUNT(*) FROM sensor_readings').fetchone()[0]
            dst.close()
        src.close()
        os.replace(temp, target)
        print(f'Imported {count} sensor readings into persistent storage.')
    finally:
        temp.unlink(missing_ok=True)
