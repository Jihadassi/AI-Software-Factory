BEGIN;

CREATE TABLE IF NOT EXISTS cars (
    id INTEGER PRIMARY KEY,
    make TEXT NOT NULL,
    model TEXT NOT NULL,
    image TEXT NOT NULL,
    image_author TEXT NOT NULL,
    source_url TEXT NOT NULL,
    license_name TEXT NOT NULL,
    license_url TEXT NOT NULL,
    year INTEGER,
    price INTEGER,
    UNIQUE (make, model)
);

-- Demonstration prices are stored in whole Danish kroner (DKK).
-- Catalog years represent the start of production for each model.
INSERT INTO cars (make, model, image, image_author, source_url, license_name, license_url, year, price)
VALUES
    ('Ford', 'Mustang Mach-E', 'ford-mustang-mach-e.jpg', 'Vauxford',
     'https://commons.wikimedia.org/wiki/File:2021_Ford_Mustang_Mach-E_Standard_Range_Front.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 2020, 349995),
    ('Hyundai', 'IONIQ 5', 'hyundai-ioniq-5.jpg', 'crash71100',
     'https://commons.wikimedia.org/wiki/File:Hyundai_Ioniq_5_(front).jpg',
     'CC0 1.0', 'https://creativecommons.org/publicdomain/zero/1.0/', 2021, 329995),
    ('Toyota', 'Yaris TS', 'toyota-yaris-ts.jpg', 'crash71100',
     'https://commons.wikimedia.org/wiki/File:Toyota_Yaris_TS_2021.jpg',
     'CC0 1.0', 'https://creativecommons.org/publicdomain/zero/1.0/', 2001, 79995)
ON CONFLICT (make, model) DO UPDATE SET
    year = COALESCE(cars.year, excluded.year),
    price = COALESCE(cars.price, excluded.price)
WHERE cars.year IS NULL OR cars.price IS NULL;

-- Correct the former seed year in existing catalogs.
UPDATE cars SET year = 2020
WHERE make = 'Ford' AND model = 'Mustang Mach-E' AND year = 2021;

UPDATE cars SET year = 2001
WHERE make = 'Toyota' AND model = 'Yaris TS' AND year = 2021;

COMMIT;
