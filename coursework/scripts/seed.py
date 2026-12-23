"""Deterministic operational fixture, separate from the performance dataset."""

import os

import psycopg
from query_files import load_sql


def seed(dsn=None):
    with psycopg.connect(dsn or os.environ["ADMIN_DATABASE_URL"]) as c:
        c.execute(load_sql("maintenance/seed/lock"))
        c.execute(load_sql("maintenance/seed/set_search_path"))
        if c.execute(load_sql("maintenance/seed/already_seeded")).fetchone():
            print("Operational seed already exists")
            return
        cid = c.execute(load_sql("maintenance/seed/create_conference")).fetchone()[0]
        c.execute(load_sql("maintenance/seed/set_capacity"), (cid,))
        room = c.execute(load_sql("maintenance/seed/create_room")).fetchone()[0]
        c.execute(load_sql("maintenance/seed/create_section"), (cid, room))
        for n in range(1, 601):
            pid = c.execute(
                load_sql("maintenance/seed/create_participant"),
                (
                    "Учебный участник " + str(n),
                    f"course.{n}@example.org",
                    None if n % 4 == 0 else "Технический университет",
                ),
            ).fetchone()[0]
            c.execute(load_sql("maintenance/seed/register"), (cid, pid))
            c.execute(load_sql("maintenance/seed/set_registration_date"), (n, cid, pid))
            if n <= 400:
                c.execute(load_sql("maintenance/seed/confirm"), (cid, pid))
                c.execute(load_sql("maintenance/seed/set_payment_date"), (n, cid, pid))
            if 351 <= n <= 450:
                c.execute(load_sql("maintenance/seed/cancel"), (cid, pid))
            if n <= 4:
                c.execute(
                    load_sql("maintenance/seed/create_talk"),
                    (cid, pid, "Практика PostgreSQL " + str(n)),
                )
        c.execute(load_sql("maintenance/seed/set_ticket_dates"), (cid,))
        c.execute(load_sql("maintenance/seed/set_refund_dates"), (cid,))
        c.execute(load_sql("maintenance/seed/refresh_sales"))
        total = c.execute(load_sql("maintenance/seed/count_rows")).fetchone()[0]
        print("Seeded; operational rows:", total)


if __name__ == "__main__":
    seed()
