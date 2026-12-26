-- Рейтинг залов по часам использования; сохраняются ещё не занятые помещения.
WITH usage AS (
    SELECT
        r.room_id,
        r.room_name,
        r.venue_address,
        count(s.section_no) AS sections,
        coalesce(sum(extract(epoch FROM (s.ends_at - s.starts_at)) / 3600), 0) AS hours
    FROM lab1.rooms r
        LEFT JOIN lab1.sections s USING (room_id)
    GROUP BY
        r.room_id
)
SELECT
    *,
    rank() OVER (ORDER BY hours DESC) AS utilization_rank
    FROM usage
    ORDER BY
        utilization_rank,
        room_id;
