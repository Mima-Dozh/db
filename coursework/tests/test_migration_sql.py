"""Совместимость вынесенных функций с уже применёнными миграциями."""

import hashlib
from pathlib import Path

import pytest

from scripts.migration_sql import compatible_checksums, load_functions, load_migration

ROOT = Path(__file__).resolve().parents[1]
# Суммы сохранённых миграций до выноса функций.
# Миграция 006 намеренно изменена: создание auth_rate_limits удалено.
ORIGINAL_CHECKSUMS = {
    "001_labs.sql": "fa80eade7ff17087e3522f97f29ac8932231705519c175c49889cad1a79cac08",
    "002_business.sql": "1eeaadaf063fc3a6ac1c8dcb5a5043d4073063dd9401b00ef965ca0fc6f4e1af",
    "004_function_search_path.sql": "5c43bb77c30fd935efa24839513275234b4ae710135d1ae6e5aeb77f5b03fb4a",
    "005_organizations.sql": "5fb25f2139f990241538506f3cae6933e4b1544ae0897e6545d6e0be37d53735",
    "007_application_operations.sql": "0dc1e5984db3eb375d812e2a2fc35833a42a84b10afd4165b7b1d8769abaf827",
    "008_participant_import.sql": "754f4e670c89d22324f5f9b2f96eb2a0d1b78fa6ae4ff05b7215a39278386b34",
    "009_conference_details.sql": "a55f54c86e94871d2963d777355cfbaa3c975c09339d273c3c7cea9f2af42ea0",
    "010_attendee_signup.sql": "22d9a5d4c65dd4454cb2db8267882d667465f19ef7e6972cf1029a12176b6f6d",
}


@pytest.mark.parametrize("name,checksum", ORIGINAL_CHECKSUMS.items())
def test_existing_migration_checksum_is_preserved(name, checksum):
    functions = load_functions(ROOT / "sql/functions")
    path = ROOT / "sql/migrations" / name
    source = load_migration(path, functions)
    assert checksum in compatible_checksums(path, source)


def test_function_edit_changes_migration_checksum():
    functions = load_functions(ROOT / "sql/functions")
    path = ROOT / "sql/migrations/002_business.sql"
    before = load_migration(path, functions)
    functions[b"002_business.confirm_registration"] += b"\n-- changed"
    after = load_migration(path, functions)
    assert hashlib.sha256(after).digest() != hashlib.sha256(before).digest()
    assert compatible_checksums(path, before).isdisjoint(
        compatible_checksums(path, after)
    )


def test_expansion_preserves_order_and_whitespace(tmp_path):
    path = tmp_path / "migration.sql"
    path.write_bytes(
        b"SELECT 1;\n-- include-function: 001_a.first\n\n"
        b"-- include-function: 001_a.second\nSELECT 2;\n"
    )
    source = load_migration(
        path, {b"001_a.first": b"FIRST;", b"001_a.second": b"SECOND;"}
    )
    assert source == b"SELECT 1;\nFIRST;\n\nSECOND;\nSELECT 2;\n"


@pytest.mark.parametrize(
    "source,message",
    [
        (b"-- include-function: 001_a.missing\n", "Unknown SQL function"),
        (b"-- include-function: invalid name\n", "Malformed function include"),
    ],
)
def test_invalid_include_fails(tmp_path, source, message):
    path = tmp_path / "migration.sql"
    path.write_bytes(source)
    with pytest.raises(ValueError, match=message):
        load_migration(path, {})


@pytest.mark.parametrize(
    "source,message",
    [
        (
            b"-- function: 001_a.first\nSELECT 1;\n",
            "Malformed SQL function block",
        ),
        (
            b"-- function: 001_a.first\n-- function: 001_a.second\n"
            b"SELECT 1;\n-- end-function\n",
            "Nested SQL function block",
        ),
        (
            b"-- function: 001_a.first\nSELECT 1;\n-- end-function\n" * 2,
            "Duplicate SQL function block",
        ),
    ],
)
def test_invalid_function_blocks_fail(tmp_path, source, message):
    path = tmp_path / "functions.sql"
    path.write_bytes(source)
    with pytest.raises(ValueError, match=message):
        load_functions(tmp_path)


def test_functions_are_loaded_from_multiple_files(tmp_path):
    (tmp_path / "audit.sql").write_bytes(
        b"-- function: 001_a.audit\nSELECT 1;\n-- end-function\n"
    )
    (tmp_path / "reports.sql").write_bytes(
        b"-- function: 001_a.report\nSELECT 2;\n-- end-function\n"
    )
    assert load_functions(tmp_path) == {
        b"001_a.audit": b"SELECT 1;",
        b"001_a.report": b"SELECT 2;",
    }


def test_duplicate_blocks_across_files_fail(tmp_path):
    body = b"-- function: 001_a.first\nSELECT 1;\n-- end-function\n"
    (tmp_path / "audit.sql").write_bytes(body)
    (tmp_path / "reports.sql").write_bytes(body)
    with pytest.raises(ValueError, match="Duplicate SQL function block"):
        load_functions(tmp_path)


def test_missing_functions_directory_fails(tmp_path):
    with pytest.raises(NotADirectoryError):
        load_functions(tmp_path / "missing")


def test_empty_functions_directory_fails(tmp_path):
    with pytest.raises(ValueError, match="No SQL function files"):
        load_functions(tmp_path)


def test_formatting_manifest_matches_all_current_migrations():
    import json

    directory = ROOT / "sql/migrations"
    manifest = json.loads((directory / "formatting_checksums.json").read_text())
    functions = load_functions(ROOT / "sql/functions")
    assert set(manifest) == {path.name for path in directory.glob("*.sql")}
    for name, entry in manifest.items():
        path = directory / name
        source = load_migration(path, functions)
        assert hashlib.sha256(source).hexdigest() == entry["formatted_sha256"]
        assert set(entry["previous_sha256"]) <= compatible_checksums(path, source)
        changed = source + b"\nSELECT 1;\n"
        assert compatible_checksums(path, changed) == {hashlib.sha256(changed).hexdigest()}


def test_formatting_compatibility_does_not_accept_old_auth_table():
    path = ROOT / "sql/migrations/006_accounts.sql"
    source = load_migration(path, load_functions(ROOT / "sql/functions"))
    assert "7495f26a435e234f216d890d9153ef29b1685635e337a064e6794f0fda815705" not in compatible_checksums(path, source)


def test_migrate_accepts_previous_checksums_without_rewriting_history(admin):
    import json
    import subprocess
    import sys

    manifest = json.loads((ROOT / "sql/migrations/formatting_checksums.json").read_text())
    history = admin.execute("SELECT version, checksum FROM public.schema_migrations ORDER BY version").fetchall()
    try:
        for name, entry in manifest.items():
            admin.execute("UPDATE public.schema_migrations SET checksum=%s WHERE version=%s", (entry["previous_sha256"][0], name))
        before = admin.execute("SELECT * FROM public.schema_migrations ORDER BY version").fetchall()
        result = subprocess.run([sys.executable, "scripts/migrate.py"], cwd=ROOT, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        assert admin.execute("SELECT * FROM public.schema_migrations ORDER BY version").fetchall() == before
        admin.execute("UPDATE public.schema_migrations SET checksum=%s WHERE version='002_business.sql'", ('0' * 64,))
        result = subprocess.run([sys.executable, "scripts/migrate.py"], cwd=ROOT, capture_output=True, text=True)
        assert result.returncode != 0
        assert "Applied migration was changed: 002_business.sql" in result.stderr
    finally:
        for name, checksum in history:
            admin.execute("UPDATE public.schema_migrations SET checksum=%s WHERE version=%s", (checksum, name))
