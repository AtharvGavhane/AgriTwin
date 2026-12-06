
import sqlite3
from pathlib import Path

SOURCE = Path("/tmp/windows-history.db")
TARGET = Path("/data/agritwin.db")

TABLES = ["sensor_readings", "weather_readings"]

if not SOURCE.is_file() or not TARGET.is_file():
    raise FileNotFoundError("Source or target database missing")

source = sqlite3.connect(
    SOURCE.as_uri() + "?mode=ro", uri=True
)
target = sqlite3.connect(TARGET, timeout=30)

try:
    for db in (source, target):
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("Database integrity check failed")

    target.execute("BEGIN IMMEDIATE")

    for table in TABLES:
        source_columns = [
            row[1] for row in
            source.execute(f"PRAGMA table_info({table})")
            if row[1] != "id"
        ]

        target_columns = [
            row[1] for row in
            target.execute(f"PRAGMA table_info({table})")
            if row[1] != "id"
        ]

        if set(source_columns) != set(target_columns):
            raise RuntimeError(f"Schema mismatch: {table}")

        columns = ", ".join(source_columns)
        placeholders = ", ".join("?" for _ in source_columns)

        before = target.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        existing = set(
            target.execute(
                f"SELECT {columns} FROM {table}"
            ).fetchall()
        )

        rows = source.execute(
            f"SELECT {columns} FROM {table} ORDER BY id"
        ).fetchall()

        inserted = 0
        skipped = 0

        for row in rows:
            if row in existing:
                skipped += 1
                continue

            target.execute(
                f"INSERT INTO {table} ({columns}) "
                f"VALUES ({placeholders})",
                row
            )

            existing.add(row)
            inserted += 1

        after = target.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(f"\nTable: {table}")
        print(f"Before migration: {before}")
        print(f"Historical records: {len(rows)}")
        print(f"Inserted: {inserted}")
        print(f"Duplicates skipped: {skipped}")
        print(f"Final total: {after}")

        if after != before + inserted:
            raise RuntimeError("Record count mismatch")

    if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise RuntimeError("Final integrity check failed")

    target.commit()
    print("\nDATABASE MIGRATION SUCCESSFUL!")

except Exception:
    target.rollback()
    print("\nMigration failed. Changes rolled back.")
    raise

finally:
    source.close()
    target.close()
