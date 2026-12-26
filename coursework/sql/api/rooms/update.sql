WITH LOCKED AS MATERIALIZED (
    SELECT
        room_id
    FROM lab1.rooms
    WHERE room_id = %(key_room_id)s
    FOR UPDATE)
UPDATE lab1.rooms
SET
    venue_address = %(venue_address)s,
    room_name = %(room_name)s,
    capacity = %(capacity)s
WHERE (room_id) IN (
    SELECT
        room_id
    FROM LOCKED)
RETURNING
    *;
