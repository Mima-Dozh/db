INSERT INTO rooms (venue_address, room_name, capacity)
    VALUES ('Учебный конгресс-центр', 'Большой зал', 1000)
RETURNING
    room_id;
