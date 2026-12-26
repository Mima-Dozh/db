INSERT INTO lab1.rooms (venue_address, room_name, capacity)
    VALUES (%(venue_address)s, %(room_name)s, %(capacity)s)
RETURNING
    *;
