from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class AnalysisRecord:
    analysis_id: str
    created_at: str
    file_name: str
    query: str
    analysis: Dict[str, Any]
    raw: str


def init_db(db_path: str = "analysis_results.db") -> None:
    path = Path(db_path)
    conn = sqlite3.connect(path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
              analysis_id TEXT PRIMARY KEY,
              created_at TEXT NOT NULL,
              file_name TEXT NOT NULL,
              query TEXT NOT NULL,
              analysis_json TEXT NOT NULL,
              raw TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def save_analysis(
    *,
    analysis_id: str,
    file_name: str,
    query: str,
    analysis: Dict[str, Any],
    raw: str,
    db_path: str = "analysis_results.db",
) -> None:
    created_at = datetime.now(timezone.utc).isoformat()
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            INSERT INTO analyses (analysis_id, created_at, file_name, query, analysis_json, raw)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (analysis_id, created_at, file_name, query, json.dumps(analysis), raw),
        )
        conn.commit()
    finally:
        conn.close()


def get_analysis(analysis_id: str, db_path: str = "analysis_results.db") -> Optional[AnalysisRecord]:
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute(
            """
            SELECT analysis_id, created_at, file_name, query, analysis_json, raw
            FROM analyses
            WHERE analysis_id = ?
            """,
            (analysis_id,),
        )
        row = cur.fetchone()
        if not row:
            return None
        return AnalysisRecord(
            analysis_id=row[0],
            created_at=row[1],
            file_name=row[2],
            query=row[3],
            analysis=json.loads(row[4]),
            raw=row[5],
        )
    finally:
        conn.close()


def list_analyses(limit: int = 20, db_path: str = "analysis_results.db") -> List[AnalysisRecord]:
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute(
            """
            SELECT analysis_id, created_at, file_name, query, analysis_json, raw
            FROM analyses
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        )
        out: List[AnalysisRecord] = []
        for row in cur.fetchall():
            out.append(
                AnalysisRecord(
                    analysis_id=row[0],
                    created_at=row[1],
                    file_name=row[2],
                    query=row[3],
                    analysis=json.loads(row[4]),
                    raw=row[5],
                )
            )
        return out
    finally:
        conn.close()

