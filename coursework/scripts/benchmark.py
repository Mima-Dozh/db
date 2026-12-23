"""Three real query patterns on >=100,000 rows, before/after secondary indexes."""

import argparse
import json
import os
import statistics
import uuid
from pathlib import Path

import psycopg
from psycopg import sql
from query_files import load_sql

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=100000)
    args = parser.parse_args()
    if args.rows < 100000:
        parser.error("--rows must be >= 100000")
    schema = "perf_" + uuid.uuid4().hex[:12]
    results = {}
    plans = {}
    with psycopg.connect(
        os.environ.get("ADMIN_DATABASE_URL", "dbname=conference_coursework"),
        autocommit=True,
    ) as c:
        c.execute(
            sql.SQL(load_sql("maintenance/benchmark/create_schema")).format(
                sql.Identifier(schema)
            )
        )
        try:
            c.execute(
                sql.SQL(load_sql("maintenance/benchmark/set_search_path")).format(
                    sql.Identifier(schema)
                )
            )
            c.execute(load_sql("maintenance/benchmark/create_participants"))
            c.execute(load_sql("maintenance/benchmark/create_conferences"))
            c.execute(load_sql("maintenance/benchmark/create_registrations"))
            c.execute(load_sql("maintenance/benchmark/create_payments"))
            c.execute(load_sql("maintenance/benchmark/seed_participants"))
            c.execute(
                load_sql("maintenance/benchmark/seed_conferences"),
                ((args.rows + 14999) // 10000,),
            )
            reg_insert = load_sql("maintenance/benchmark/seed_registrations")
            c.execute(reg_insert, (1, args.rows))
            c.execute(load_sql("maintenance/benchmark/seed_payments"), (args.rows,))
            for table in ("participants", "conferences", "registrations", "payments"):
                c.execute(
                    sql.SQL(load_sql("maintenance/benchmark/analyze")).format(
                        sql.Identifier(table)
                    )
                )
            queries = {
                "История участника": load_sql("maintenance/benchmark/participant_history"),
                "Ожидающие за период": load_sql(
                    "maintenance/benchmark/pending_registrations"
                ),
                "Оплаты за день": load_sql("maintenance/benchmark/daily_payments"),
            }
            for phase in ("before", "after"):
                if phase == "after":
                    c.execute(load_sql("maintenance/benchmark/index_history"))
                    c.execute(load_sql("maintenance/benchmark/index_pending"))
                    c.execute(load_sql("maintenance/benchmark/index_payments"))
                    c.execute(load_sql("maintenance/benchmark/analyze_registrations"))
                    c.execute(load_sql("maintenance/benchmark/analyze_payments"))
                for name, query in queries.items():
                    c.execute(query).fetchall()  # одинаковый прогрев
                    samples = []
                    for i in range(5):
                        plan = c.execute(
                            sql.SQL(load_sql("maintenance/benchmark/explain")).format(
                                query=sql.SQL(query)
                            )
                        ).fetchone()[0][0]
                        samples.append(plan["Execution Time"])
                        plans.setdefault(name, {}).setdefault(phase, []).append(plan)
                    results.setdefault(name, {})[phase] = {
                        "median_ms": statistics.median(samples),
                        "times_ms": samples,
                        "shared_hit_blocks": plan["Plan"]["Shared Hit Blocks"],
                        "shared_read_blocks": plan["Plan"]["Shared Read Blocks"],
                    }
                with c.transaction(force_rollback=True):
                    plan = c.execute(
                        sql.SQL(load_sql("maintenance/benchmark/explain")).format(
                            query=sql.SQL(reg_insert)
                        ),
                        (args.rows + 1, args.rows + 5000),
                    ).fetchone()[0][0]
                    results.setdefault("INSERT 5000 регистраций", {})[phase] = {
                        "median_ms": plan["Execution Time"],
                        "note": "one run, rollback, includes FK checks",
                    }
            version = c.execute(load_sql("maintenance/benchmark/version")).fetchone()[0]
            out = {
                "postgres": version,
                "rows_per_operation_table": args.rows,
                "results": results,
                "plans": plans,
            }
            (ROOT / "results/benchmark.json").write_text(
                json.dumps(out, ensure_ascii=False, indent=2)
            )
            lines = [
                "# Измерения производительности",
                "",
                version,
                "",
                f"В отдельной схеме: {args.rows:,} регистраций, {args.rows:,} оплат, 10 000 участников. Основные учебные данные не изменяются.",
                "",
                "Для SELECT: прогрев и медиана пяти запусков EXPLAIN (ANALYZE, BUFFERS). Настройки планировщика не менялись. INSERT: один запуск каждой фазы с откатом, результат ориентировочный.",
                "",
                "| Запрос | До, мс | После, мс | До / после |",
                "|---|---:|---:|---:|",
            ]
            for name, r in results.items():
                b = r["before"]["median_ms"]
                a = r["after"]["median_ms"]
                lines.append(f"| {name} | {b:.3f} | {a:.3f} | {b / a:.2f} |")
            lines.extend(
                [
                    "",
                    "JSON содержит полные планы, буферы и все пять времён каждого SELECT. Вторичные индексы добавляют место и работу при INSERT/UPDATE/DELETE; замер INSERT включает также внешние ключи. Замеры зависят от кэша и оборудования, переносить абсолютные значения на другой сервер нельзя.",
                    "",
                    "Платёжные строки в нагрузочной схеме предназначены для исследования планов: набор не моделирует завершённую оплату каждой регистрации. Бизнес-сценарии проверяются отдельно на основной модели.",
                ]
            )
            (ROOT / "results/benchmark.md").write_text("\n".join(lines) + "\n")
            print("\n".join(lines))
        finally:
            c.execute(
                sql.SQL(load_sql("maintenance/benchmark/drop_schema")).format(
                    sql.Identifier(schema)
                )
            )


if __name__ == "__main__":
    main()
