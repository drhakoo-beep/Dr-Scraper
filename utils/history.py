import sqlite3
from collections import Counter
from datetime import datetime, timezone


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class HistoryStore:
    def __init__(self, path):
        self.path = path
        self.connection = sqlite3.connect(path)
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.execute("PRAGMA foreign_keys=ON")
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                candidates INTEGER NOT NULL DEFAULT 0,
                passed INTEGER NOT NULL DEFAULT 0,
                flaky INTEGER NOT NULL DEFAULT 0,
                failed INTEGER NOT NULL DEFAULT 0,
                unavailable INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
                target TEXT NOT NULL,
                protocol TEXT NOT NULL,
                address TEXT NOT NULL,
                status TEXT NOT NULL,
                reason TEXT NOT NULL,
                response_ms INTEGER NOT NULL,
                http_status INTEGER NOT NULL,
                attempts INTEGER NOT NULL,
                checked_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS proxy_state (
                protocol TEXT NOT NULL,
                address TEXT NOT NULL,
                target TEXT NOT NULL,
                status TEXT NOT NULL,
                reason TEXT NOT NULL,
                response_ms INTEGER NOT NULL,
                attempts INTEGER NOT NULL,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                last_success_at TEXT,
                check_count INTEGER NOT NULL DEFAULT 1,
                success_count INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (protocol, address, target)
            );
            CREATE INDEX IF NOT EXISTS idx_checks_run ON checks(run_id);
            CREATE INDEX IF NOT EXISTS idx_checks_target_status ON checks(target, status);
            CREATE INDEX IF NOT EXISTS idx_proxy_state_target_status ON proxy_state(target, status);
            CREATE TABLE IF NOT EXISTS source_checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
                url TEXT NOT NULL,
                status TEXT NOT NULL,
                proxy_count INTEGER NOT NULL,
                new_count INTEGER NOT NULL,
                duplicate_count INTEGER NOT NULL,
                duration_ms INTEGER NOT NULL,
                retries INTEGER NOT NULL,
                reason TEXT NOT NULL,
                checked_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS source_state (
                url TEXT PRIMARY KEY,
                last_status TEXT NOT NULL,
                last_proxy_count INTEGER NOT NULL,
                last_new_count INTEGER NOT NULL,
                last_duplicate_count INTEGER NOT NULL,
                last_duration_ms INTEGER NOT NULL,
                last_retries INTEGER NOT NULL,
                last_reason TEXT NOT NULL,
                last_checked TEXT NOT NULL,
                check_count INTEGER NOT NULL DEFAULT 1,
                successful_checks INTEGER NOT NULL DEFAULT 0,
                total_proxies INTEGER NOT NULL DEFAULT 0,
                total_new INTEGER NOT NULL DEFAULT 0,
                total_duplicates INTEGER NOT NULL DEFAULT 0,
                total_duration_ms INTEGER NOT NULL DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_source_checks_run ON source_checks(run_id);
            CREATE TABLE IF NOT EXISTS source_validation_runs (
                run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
                url TEXT NOT NULL,
                tested_count INTEGER NOT NULL,
                passed_count INTEGER NOT NULL,
                flaky_count INTEGER NOT NULL,
                failed_count INTEGER NOT NULL,
                unavailable_count INTEGER NOT NULL,
                PRIMARY KEY (run_id, url)
            );
            CREATE TABLE IF NOT EXISTS source_quality (
                url TEXT PRIMARY KEY,
                tested_count INTEGER NOT NULL DEFAULT 0,
                passed_count INTEGER NOT NULL DEFAULT 0,
                flaky_count INTEGER NOT NULL DEFAULT 0,
                failed_count INTEGER NOT NULL DEFAULT 0,
                unavailable_count INTEGER NOT NULL DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_source_validation_run ON source_validation_runs(run_id);
            """
        )
        self.connection.commit()

    def start_run(self, target, candidates):
        cursor = self.connection.execute(
            "INSERT INTO runs (target, started_at, candidates) VALUES (?, ?, ?)",
            (target, _now(), candidates),
        )
        self.connection.commit()
        return cursor.lastrowid

    def record_result(self, run_id, target, result):
        checked_at = result.checked_at or _now()
        self.connection.execute(
            """INSERT INTO checks
            (run_id, target, protocol, address, status, reason, response_ms, http_status, attempts, checked_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                run_id, target, result.protocol, result.address, result.status, result.reason,
                result.response_ms, result.http_status, result.attempts, checked_at,
            ),
        )
        success = result.status in ("passed", "flaky")
        self.connection.execute(
            """INSERT INTO proxy_state
            (protocol, address, target, status, reason, response_ms, attempts, first_seen,
             last_seen, last_success_at, check_count, success_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
            ON CONFLICT(protocol, address, target) DO UPDATE SET
                status=excluded.status,
                reason=excluded.reason,
                response_ms=excluded.response_ms,
                attempts=excluded.attempts,
                last_seen=excluded.last_seen,
                last_success_at=COALESCE(excluded.last_success_at, proxy_state.last_success_at),
                check_count=proxy_state.check_count + 1,
                success_count=proxy_state.success_count + excluded.success_count""",
            (
                result.protocol, result.address, target, result.status, result.reason,
                result.response_ms, result.attempts, checked_at, checked_at,
                checked_at if success else None, int(success),
            ),
        )

    def record_source_results(self, run_id, reports):
        checked_at = _now()
        for report in reports:
            self.connection.execute(
                """INSERT INTO source_checks
                (run_id, url, status, proxy_count, new_count, duplicate_count,
                 duration_ms, retries, reason, checked_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    run_id, report["url"], report["status"], report["proxy_count"],
                    report["new_count"], report["duplicate_count"], report["duration_ms"],
                    report["retries"], report["reason"], checked_at,
                ),
            )
            success = int(report["status"] == "ok")
            self.connection.execute(
                """INSERT INTO source_state
                (url, last_status, last_proxy_count, last_new_count, last_duplicate_count,
                 last_duration_ms, last_retries, last_reason, last_checked, check_count,
                 successful_checks, total_proxies, total_new, total_duplicates, total_duration_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET
                    last_status=excluded.last_status,
                    last_proxy_count=excluded.last_proxy_count,
                    last_new_count=excluded.last_new_count,
                    last_duplicate_count=excluded.last_duplicate_count,
                    last_duration_ms=excluded.last_duration_ms,
                    last_retries=excluded.last_retries,
                    last_reason=excluded.last_reason,
                    last_checked=excluded.last_checked,
                    check_count=source_state.check_count + 1,
                    successful_checks=source_state.successful_checks + excluded.successful_checks,
                    total_proxies=source_state.total_proxies + excluded.total_proxies,
                    total_new=source_state.total_new + excluded.total_new,
                    total_duplicates=source_state.total_duplicates + excluded.total_duplicates,
                    total_duration_ms=source_state.total_duration_ms + excluded.total_duration_ms""",
                (
                    report["url"], report["status"], report["proxy_count"], report["new_count"],
                    report["duplicate_count"], report["duration_ms"], report["retries"],
                    report["reason"], checked_at, success, report["proxy_count"],
                    report["new_count"], report["duplicate_count"], report["duration_ms"],
                ),
            )
        self.connection.commit()

    def record_source_validations(self, run_id, reports, results):
        result_map = {result.proxy: result for result in results}
        for report in reports:
            matched = [result_map[proxy] for proxy in report.get("proxies", []) if proxy in result_map]
            counts = Counter(result.status for result in matched)
            values = (
                run_id,
                report["url"],
                len(matched),
                counts.get("passed", 0),
                counts.get("flaky", 0),
                counts.get("failed", 0),
                counts.get("unavailable", 0),
            )
            self.connection.execute(
                """INSERT INTO source_validation_runs
                (run_id, url, tested_count, passed_count, flaky_count, failed_count, unavailable_count)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                values,
            )
            self.connection.execute(
                """INSERT INTO source_quality
                (url, tested_count, passed_count, flaky_count, failed_count, unavailable_count)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET
                    tested_count=source_quality.tested_count + excluded.tested_count,
                    passed_count=source_quality.passed_count + excluded.passed_count,
                    flaky_count=source_quality.flaky_count + excluded.flaky_count,
                    failed_count=source_quality.failed_count + excluded.failed_count,
                    unavailable_count=source_quality.unavailable_count + excluded.unavailable_count""",
                (
                    report["url"], len(matched), counts.get("passed", 0),
                    counts.get("flaky", 0), counts.get("failed", 0), counts.get("unavailable", 0),
                ),
            )
        self.connection.commit()

    def finish_run(self, run_id, counts):
        self.connection.execute(
            """UPDATE runs SET finished_at=?, passed=?, flaky=?, failed=?, unavailable=? WHERE id=?""",
            (
                _now(), counts.get("passed", 0), counts.get("flaky", 0),
                counts.get("failed", 0), counts.get("unavailable", 0), run_id,
            ),
        )
        self.connection.commit()

    def summary(self):
        rows = self.connection.execute(
            "SELECT status, COUNT(*) FROM proxy_state GROUP BY status"
        ).fetchall()
        totals = {status: count for status, count in rows}
        recent = self.connection.execute(
            "SELECT target, started_at, candidates, passed, flaky, failed, unavailable "
            "FROM runs ORDER BY id DESC LIMIT 5"
        ).fetchall()
        sources = self.connection.execute(
            "SELECT s.url, s.check_count, s.successful_checks, s.total_proxies, s.total_new, "
            "s.total_duplicates, s.total_duration_ms, COALESCE(q.tested_count, 0), "
            "COALESCE(q.passed_count, 0), COALESCE(q.flaky_count, 0), "
            "COALESCE(q.failed_count, 0), COALESCE(q.unavailable_count, 0) "
            "FROM source_state s LEFT JOIN source_quality q ON q.url=s.url "
            "ORDER BY CASE WHEN COALESCE(q.tested_count, 0) > 0 THEN "
            "(COALESCE(q.passed_count, 0) + COALESCE(q.flaky_count, 0)) * 1.0 / q.tested_count "
            "ELSE 0 END DESC, q.tested_count DESC, s.total_new DESC LIMIT 8"
        ).fetchall()
        return totals, recent, sources

    def close(self):
        self.connection.close()
