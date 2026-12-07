CREATE TABLE event (
    id SERIAL PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    event_date DATE NOT NULL
);

INSERT INTO event (name, event_date) VALUES
    ('Union Games', '2026-03-12'),
    ('Faculty Meetup', '2026-04-25'),
    ('City Cup', '2026-06-03'),
    ('Research Forum', '2026-09-18');
