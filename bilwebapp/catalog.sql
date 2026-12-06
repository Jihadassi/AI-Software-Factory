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
    UNIQUE (make, model)
);

INSERT INTO cars (make, model, image, image_author, source_url, license_name, license_url)
VALUES
    ('Ford', 'Mustang Mach-E', 'ford-mustang-mach-e.jpg', 'Vauxford',
     'https://commons.wikimedia.org/wiki/File:2021_Ford_Mustang_Mach-E_Standard_Range_Front.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/'),
    ('Hyundai', 'IONIQ 5', 'hyundai-ioniq-5.jpg', 'crash71100',
     'https://commons.wikimedia.org/wiki/File:Hyundai_Ioniq_5_(front).jpg',
     'CC0 1.0', 'https://creativecommons.org/publicdomain/zero/1.0/'),
    ('Toyota', 'Yaris TS', 'toyota-yaris-ts.jpg', 'crash71100',
     'https://commons.wikimedia.org/wiki/File:Toyota_Yaris_TS_2021.jpg',
     'CC0 1.0', 'https://creativecommons.org/publicdomain/zero/1.0/')
ON CONFLICT (make, model) DO NOTHING;

COMMIT;
