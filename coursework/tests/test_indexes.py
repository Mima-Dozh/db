"""Новая БД создаётся без пяти дополнительных индексов типовой нагрузки."""


def test_optional_indexes_absent_and_primary_key_preserved(admin):
    indexes = {
        row[0]
        for row in admin.execute(
            "SELECT indexname FROM pg_indexes WHERE schemaname = 'lab1'"
        ).fetchall()
    }
    optional_indexes = {
        "registrations_participant_history",
        "registrations_pending_date",
        "payments_date",
        "talks_speaker",
        "sections_room",
    }
    assert indexes.isdisjoint(optional_indexes)
    assert "pk_registrations" in indexes
