UPDATE lab1.rooms
SET venue_address = %(venue_address)s,
    room_name = %(room_name)s,
    capacity = %(capacity)s
WHERE room_id = %(key_room_id)s
RETURNING *;
