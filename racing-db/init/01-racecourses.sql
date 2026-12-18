-- Hippodromes fournis : table créée et remplie à l'initialisation de la base de données.
CREATE TABLE racecourses (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL
);

INSERT INTO racecourses (name, city) VALUES
    ('Hippodrome du Grand Pré', 'Nancy'),
    ('Hippodrome des Trois Ormes', 'Strasbourg'),
    ('Hippodrome de la Plaine', 'Paris');
