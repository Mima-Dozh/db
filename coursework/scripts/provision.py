"""Provision one restricted application role; credentials come only from env."""

import os

import psycopg
from psycopg import sql
from query_files import load_sql


def provision():
    role = os.environ.get("APP_DB_USER", "conference_app")
    password = os.environ["APP_DB_PASSWORD"]
    if len(password) < 16:
        raise ValueError("APP_DB_PASSWORD must contain at least 16 characters")
    with psycopg.connect(os.environ["ADMIN_DATABASE_URL"]) as conn:
        if not conn.execute(
            load_sql("maintenance/provision/find_role"), (role,)
        ).fetchone():
            conn.execute(
                sql.SQL(load_sql("maintenance/provision/create_role")).format(
                    sql.Identifier(role)
                )
            )
        conn.execute(
            sql.SQL(load_sql("maintenance/provision/configure_role")).format(
                sql.Identifier(role), sql.Literal(password)
            )
        )
        conn.execute(load_sql("maintenance/provision/revoke_public_functions"))
        conn.execute(
            sql.SQL(load_sql("maintenance/provision/grant_schema")).format(
                sql.Identifier(role)
            )
        )
        conn.execute(
            sql.SQL(load_sql("maintenance/provision/grant_select")).format(
                sql.Identifier(role)
            )
        )
        conn.execute(
            sql.SQL(load_sql("maintenance/provision/revoke_audit")).format(
                sql.Identifier(role)
            )
        )
        conn.execute(
            sql.SQL(load_sql("maintenance/provision/revoke_sales")).format(
                sql.Identifier(role)
            )
        )
        for table in ("users", "sessions", "auth_rate_limits"):
            conn.execute(
                sql.SQL(load_sql("maintenance/provision/grant_write")).format(
                    sql.Identifier(table), sql.Identifier(role)
                )
            )
        conn.execute(
            sql.SQL(load_sql("maintenance/provision/grant_user_sequence")).format(
                sql.Identifier(role)
            )
        )
        for table in (
            "conferences",
            "participants",
            "rooms",
            "sections",
            "talks",
            "organizations",
        ):
            conn.execute(
                sql.SQL(load_sql("maintenance/provision/grant_write")).format(
                    sql.Identifier(table), sql.Identifier(role)
                )
            )
        conn.execute(
            sql.SQL(load_sql("maintenance/provision/grant_entity_sequences")).format(
                sql.Identifier(role)
            )
        )
        for signature in (
            "event_catalog(integer,integer)",
            "signup_for_conference(bigint)",
            "register_participant(bigint,bigint)",
            "confirm_registration(bigint,bigint,numeric)",
            "cancel_registration(bigint,bigint,text)",
            "set_capacity(bigint,integer)",
            "refresh_sales()",
            "require_conference(bigint)",
            "require_registration(bigint,bigint)",
            "register_owned_participant(bigint,bigint)",
            "confirm_owned_registration(bigint,bigint,numeric)",
            "cancel_owned_registration(bigint,bigint,text)",
            "set_owned_capacity(bigint,integer)",
            "create_program(jsonb,jsonb)",
            "import_participants(jsonb)",
            "create_conference(text,date,date,time,time,numeric,bigint,text,text,integer)",
            "update_conference(bigint,text,date,date,time,time,numeric,bigint,text,text,integer)",
        ):
            conn.execute(
                sql.SQL(load_sql("maintenance/provision/grant_function")).format(
                    signature=sql.SQL(signature), role=sql.Identifier(role)
                )
            )
        print("Application role provisioned")


if __name__ == "__main__":
    provision()
