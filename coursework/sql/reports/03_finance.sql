-- Комплексный отчёт: начисления, реальные оплаты, возвраты и задолженность.
WITH reg AS (
    SELECT
        conference_id,
        count(*) AS registrations,
        count(*) FILTER (WHERE status = 'confirmed') AS confirmed,
        coalesce(sum(fee_due) FILTER (WHERE status = 'registered'), 0) AS pending_fees
    FROM lab1.registrations
    GROUP BY
        conference_id
),
cash AS (
    SELECT
        p.conference_id,
        sum(p.amount) AS gross,
        coalesce(sum(r.amount), 0) AS refunded
    FROM lab1.payments p
        LEFT JOIN lab1.refunds r USING (payment_id)
    GROUP BY
        p.conference_id
),
program AS (
    SELECT
        conference_id,
        sum(talk_minutes) AS minutes,
        sum(available_minutes) AS available,
        count(*) FILTER (WHERE talks = 0) AS empty_sections
    FROM lab1.section_load
    GROUP BY
        conference_id
)
SELECT
    c.conference_id,
    c.title,
    coalesce(reg.registrations, 0) AS registrations,
    coalesce(reg.confirmed, 0) AS confirmed,
    coalesce(reg.pending_fees, 0) AS pending_fees,
    coalesce(cash.gross, 0) AS gross,
    coalesce(cash.refunded, 0) AS refunded,
    coalesce(cash.gross, 0) - coalesce(cash.refunded, 0) AS net,
    round(100.0 * program.minutes / nullif (program.available, 0), 2) AS program_fill_pct,
    coalesce(program.empty_sections, 0) AS empty_sections
FROM lab1.conferences c
    LEFT JOIN reg USING (conference_id)
    LEFT JOIN cash USING (conference_id)
    LEFT JOIN program USING (conference_id)
ORDER BY
    c.conference_id;
