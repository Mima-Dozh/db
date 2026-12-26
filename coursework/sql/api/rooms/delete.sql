WITH LOCKED AS MATERIALIZED (
    SELECT
        room_id
    FROM lab1.rooms
    WHERE room_id = %(key_room_id)s
    FOR UPDATE)
DELETE FROM lab1.rooms
WHERE (room_id) IN (
        SELECT
            room_id
        FROM LOCKED)
RETURNING
    *;
