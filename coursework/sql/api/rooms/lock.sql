SELECT
    *
FROM lab1.rooms
WHERE room_id = %(key_room_id)s
FOR UPDATE;
