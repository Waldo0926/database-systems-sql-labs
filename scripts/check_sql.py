"""Lightweight static verification for T-SQL lab scripts."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DISALLOWED_MYSQL = re.compile(r"\b(?:SHOW\s+CREATE\s+DATABASE|FOR\s+EACH\s+ROW)\b", re.IGNORECASE)


def strip_sql_comments(sql: str) -> str:
    no_block = re.sub(r"/\*[\s\S]*?\*/", "", sql)
    return re.sub(r"--[^\n]*", "", no_block)


def main() -> None:
    run_all = (ROOT / "run_all.sql").read_text(encoding="utf-8")
    referenced: list[Path] = []
    for line in run_all.splitlines():
        line = line.strip()
        if line.startswith(":r "):
            rel = line[3:].strip()
            target = (ROOT / rel).resolve()
            if not target.is_file():
                raise SystemExit(f"Missing referenced SQL file: {rel}")
            referenced.append(target)

    if not referenced:
        raise SystemExit("No :r entries found in run_all.sql")

    sql_files = sorted([*ROOT.glob("sql/*.sql"), *ROOT.glob("tests/*.sql")])
    if not sql_files:
        raise SystemExit("No SQL files found under sql/ or tests/")

    ref_set = set(referenced)
    missing_from_run_all = [f.relative_to(ROOT) for f in sql_files if f.resolve() not in ref_set]
    if missing_from_run_all:
        raise SystemExit(f"SQL files not included in run_all.sql: {missing_from_run_all}")

    for path in sql_files:
        text = path.read_text(encoding="utf-8")
        cleaned = strip_sql_comments(text)
        match = DISALLOWED_MYSQL.search(cleaned)
        if match:
            raise SystemExit(f"Non-T-SQL syntax {match.group(0)!r} found in {path.relative_to(ROOT)}")

    print(f"Verified {len(sql_files)} SQL files in run_all.sql.")


if __name__ == "__main__":
    main()
