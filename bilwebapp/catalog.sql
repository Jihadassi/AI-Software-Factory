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

CREATE TRIGGER IF NOT EXISTS validate_new_car
AFTER INSERT ON cars
BEGIN
    SELECT RAISE(ABORT, 'New cars require complete specifications and photo credits')
    WHERE trim(NEW.make) = '' OR trim(NEW.model) = ''
       OR NEW.year IS NULL OR NEW.price IS NULL
       OR trim(NEW.image) = '' OR trim(NEW.image_author) = ''
       OR trim(NEW.source_url) = '' OR trim(NEW.license_name) = '' OR trim(NEW.license_url) = '';

    SELECT RAISE(ABORT, 'New cars require a distinct make and photo')
    WHERE EXISTS (
        SELECT 1 FROM cars
        WHERE id != NEW.id
          AND (trim(make) = trim(NEW.make) COLLATE NOCASE
               OR image = NEW.image OR source_url = NEW.source_url)
    );
END;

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
     'CC0 1.0', 'https://creativecommons.org/publicdomain/zero/1.0/', 2001, 79995),
    ('BMW', 'i3', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c3/BMW_i3_%289776269723%29.jpg/960px-BMW_i3_%289776269723%29.jpg', 'Rutger van der Maar',
     'https://commons.wikimedia.org/wiki/File:BMW_i3_%289776269723%29.jpg',
     'CC BY 2.0', 'https://creativecommons.org/licenses/by/2.0/', 2013, 119995),
    ('Fiat', '500 (2007)', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/03/Fiat_500_%282007%29_front.jpg/960px-Fiat_500_%282007%29_front.jpg', 'Matthias93',
     'https://commons.wikimedia.org/wiki/File:Fiat_500_(2007)_front.jpg',
     'CC BY-SA 3.0', 'https://creativecommons.org/licenses/by-sa/3.0/', 2007, 59995),
    ('Kia', 'EV6', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a3/Kia_ev6_1gen_front.jpg/960px-Kia_ev6_1gen_front.jpg', 'Nord794ub',
     'https://commons.wikimedia.org/wiki/File:Kia_ev6_1gen_front.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 2021, 339995),
    ('Mazda', 'MX-5 (NA)', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/71/1991_Mazda_MX-5_Miata_in_Classic_Red%2C_Front_Right%2C_07-15-2022.jpg/960px-1991_Mazda_MX-5_Miata_in_Classic_Red%2C_Front_Right%2C_07-15-2022.jpg', 'Elise240SX',
     'https://commons.wikimedia.org/wiki/File:1991_Mazda_MX-5_Miata_in_Classic_Red,_Front_Right,_07-15-2022.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 1989, 109995),
    ('Škoda', 'Enyaq iV', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/4/47/%C5%A0koda_Enyaq_-_front_view.jpg/960px-%C5%A0koda_Enyaq_-_front_view.jpg', 'Ssu',
     'https://commons.wikimedia.org/wiki/File:%C5%A0koda_Enyaq_-_front_view.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 2020, 309995),
    ('Volkswagen', 'ID.3', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/cf/2020_Volkswagen_ID.3_1st_Front_%281%29.jpg/960px-2020_Volkswagen_ID.3_1st_Front_%281%29.jpg', 'Vauxford',
     'https://commons.wikimedia.org/wiki/File:2020_Volkswagen_ID.3_1st_Front_(1).jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 2019, 229995),
    ('Audi', 'e-tron', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/8/8a/2019_Audi_e-Tron_Front.jpg/960px-2019_Audi_e-Tron_Front.jpg', 'Vauxford',
     'https://commons.wikimedia.org/wiki/File:2019_Audi_e-Tron_Front.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 2018, 289995),
    ('Dacia', 'Sandero Stepway (III)', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9d/2021_Dacia_Sandero_Stepway_Prestige_TCE_1.0_Front.jpg/960px-2021_Dacia_Sandero_Stepway_Prestige_TCE_1.0_Front.jpg', 'Vauxford',
     'https://commons.wikimedia.org/wiki/File:2021_Dacia_Sandero_Stepway_Prestige_TCE_1.0_Front.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 2020, 109995),
    ('Honda', 'e', 'https://upload.wikimedia.org/wikipedia/commons/thumb/0/05/2020_Honda_e_Advance.jpg/960px-2020_Honda_e_Advance.jpg', 'Vauxford',
     'https://commons.wikimedia.org/wiki/File:2020_Honda_e_Advance.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 2020, 149995),
    ('Mercedes-Benz', 'SLC', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4c/2020_Mercedes-Benz_SLC_200_Final_Edition_2.0_Front.jpg/960px-2020_Mercedes-Benz_SLC_200_Final_Edition_2.0_Front.jpg', 'Vauxford',
     'https://commons.wikimedia.org/wiki/File:2020_Mercedes-Benz_SLC_200_Final_Edition_2.0_Front.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 2016, 259995),
    ('MINI', 'Cooper SE', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/08/2020_Mini_Cooper_S_Electric_Level_1_Front.jpg/960px-2020_Mini_Cooper_S_Electric_Level_1_Front.jpg', 'Vauxford',
     'https://commons.wikimedia.org/wiki/File:2020_Mini_Cooper_S_Electric_Level_1_Front.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 2019, 159995),
    ('Mitsubishi', 'ASX (I)', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/cb/2020_Mitsubishi_ASX_Exceed_2.0_Front.jpg/960px-2020_Mitsubishi_ASX_Exceed_2.0_Front.jpg', 'Vauxford',
     'https://commons.wikimedia.org/wiki/File:2020_Mitsubishi_ASX_Exceed_2.0_Front.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 2010, 99995),
    ('Nissan', 'Leaf (ZE1)', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/5/5b/2018_Nissan_Leaf_Tekna_Front.jpg/960px-2018_Nissan_Leaf_Tekna_Front.jpg', 'Vauxford (lysjustering af Smnt)',
     'https://commons.wikimedia.org/wiki/File:2018_Nissan_Leaf_Tekna_Front.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 2017, 129995),
    ('Peugeot', 'e-208', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/1/14/2020_Peugeot_e-208_GT.jpg/960px-2020_Peugeot_e-208_GT.jpg', 'Vauxford',
     'https://commons.wikimedia.org/wiki/File:2020_Peugeot_e-208_GT.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 2019, 139995),
    ('Vauxhall', 'Mokka-e', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1f/2021_Vauxhall_Mokka-e_Launch_Edition_Front.jpg/960px-2021_Vauxhall_Mokka-e_Launch_Edition_Front.jpg', 'Vauxford',
     'https://commons.wikimedia.org/wiki/File:2021_Vauxhall_Mokka-e_Launch_Edition_Front.jpg',
     'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 2020, 169995)
ON CONFLICT (make, model) DO UPDATE SET
    year = COALESCE(cars.year, excluded.year),
    price = COALESCE(cars.price, excluded.price)
WHERE cars.year IS NULL OR cars.price IS NULL;

-- Correct the former seed year in existing catalogs.
UPDATE cars SET year = 2020
WHERE make = 'Ford' AND model = 'Mustang Mach-E' AND year = 2021;

UPDATE cars SET year = 2001
WHERE make = 'Toyota' AND model = 'Yaris TS' AND year = 2021;

-- Replace the former factory photo in existing catalogs.
UPDATE cars SET
    image = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c3/BMW_i3_%289776269723%29.jpg/960px-BMW_i3_%289776269723%29.jpg',
    image_author = 'Rutger van der Maar',
    source_url = 'https://commons.wikimedia.org/wiki/File:BMW_i3_%289776269723%29.jpg',
    license_name = 'CC BY 2.0',
    license_url = 'https://creativecommons.org/licenses/by/2.0/'
WHERE make = 'BMW' AND model = 'i3' AND year = 2013
  AND image IN (
    'https://thumb.wikimedia.org/wikipedia/commons/thumb/d/df/BMW_i3_front.jpg/960px-BMW_i3_front.jpg',
    'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/01/BMW-i3-Side.JPG/960px-BMW-i3-Side.JPG'
  );

COMMIT;
