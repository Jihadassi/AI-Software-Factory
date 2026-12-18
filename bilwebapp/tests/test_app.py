import re
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from bilwebapp.app import create_app


class CatalogTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "cars.sqlite3"
        self.config = {"TESTING": True, "DATABASE": self.database}
        self.client = create_app(self.config).test_client()

    def test_homepage_renders_original_cars_and_local_images(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        for car in ("Ford Mustang Mach-E", "Hyundai IONIQ 5", "Toyota Yaris TS"):
            self.assertIn(f'alt="{car}"', response.get_data(as_text=True))

        with closing(sqlite3.connect(self.database)) as connection:
            filenames = connection.execute("SELECT image FROM cars WHERE id IN (1, 2, 3)").fetchall()

        self.assertEqual(len(filenames), 3)
        for (filename,) in filenames:
            with self.subTest(filename=filename):
                with self.client.get(f"/static/images/{filename}") as image:
                    self.assertEqual(image.status_code, 200)
                    self.assertEqual(image.mimetype, "image/jpeg")
                    self.assertTrue(image.data.startswith(b"\xff\xd8"))

    def test_catalog_footer_follows_main_content_with_or_without_matches(self):
        for filters in ({}, {"make": "Ukendt bilmærke"}):
            with self.subTest(filters=filters):
                page = self.client.get("/", query_string=filters).text
                self.assertIn('<body class="catalog-page" id="top">', page)
                self.assertRegex(
                    page,
                    r'</main>\s*<footer class="catalog-footer">\s*'
                    r'<a href="#top">Til toppen</a>\s*'
                    r'<p class="container">© 2026 Biloversigt – AI Software Factory\.</p>'
                    r'\s*</footer>\s*</body>',
                )

    def test_cars_show_individual_specs_in_overview_and_details(self):
        overview = self.client.get("/").text
        self.assertIn("<p>Viser 18 af 18 biler</p>", overview)
        cards = re.findall(r'<li class="car-card">.*?</li>', overview, re.DOTALL)
        self.assertEqual(len(cards), 18)

        for car, year, price in (
            ("Audi e-tron", 2018, "289.995"),
            ("Dacia Sandero Stepway (III)", 2020, "109.995"),
            ("Honda e", 2020, "149.995"),
            ("Mercedes-Benz SLC", 2016, "259.995"),
            ("MINI Cooper SE", 2019, "159.995"),
            ("Mitsubishi ASX (I)", 2010, "99.995"),
            ("Nissan Leaf (ZE1)", 2017, "129.995"),
            ("Peugeot e-208", 2019, "139.995"),
            ("Vauxhall Mokka-e", 2020, "169.995"),
            ("BMW i3", 2013, "119.995"),
            ("Fiat 500 (2007)", 2007, "59.995"),
            ("Kia EV6", 2021, "339.995"),
            ("Mazda MX-5 (NA)", 1989, "109.995"),
            ("Škoda Enyaq iV", 2020, "309.995"),
            ("Volkswagen ID.3", 2019, "229.995"),
        ):
            with self.subTest(car=car):
                matches = [card for card in cards if f'alt="{car}"' in card]
                self.assertEqual(len(matches), 1)
                card = matches[0]
                detail_path = re.search(r'href="(/cars/\d+)"', card).group(1)
                detail = self.client.get(detail_path)
                self.assertEqual(detail.status_code, 200)
                for page in (card, detail.text):
                    self.assertIn('<figure class="car-photo">', page)
                    self.assertIn(f"Årgang: {year}", page)
                    self.assertIn(f"Demopris: {price} kr.", page)
                    self.assertRegex(page, r'src="https://(?:thumb|upload)\.wikimedia\.org/')
                    self.assertIn('href="https://commons.wikimedia.org/wiki/File:', page)
                    self.assertIn('href="https://creativecommons.org/', page)

    def test_catalog_reflects_database_changes(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute(
                "UPDATE cars SET model = ? WHERE make = ?", ("Ændret model", "Ford")
            )
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("Ændret model", page)
        self.assertNotIn(">Mustang Mach-E<", page)

    def test_bmw_i3_uses_the_catalog_photo_frame_in_overview_and_details(self):
        overview = self.client.get("/").text
        bmw_card = next(
            card
            for card in re.findall(r'<li class="car-card">.*?</li>', overview, re.DOTALL)
            if 'alt="BMW i3"' in card
        )
        detail_path = re.search(r'href="(/cars/\d+)"', bmw_card).group(1)
        for page in (bmw_card, self.client.get(detail_path).text):
            self.assertIn('<figure class="car-photo">', page)
            self.assertIn('/960px-BMW_i3_%289776269723%29.jpg"', page)
            self.assertIn('File:BMW_i3_%289776269723%29.jpg"', page)
            self.assertIn("Rutger van der Maar", page)
            self.assertIn("CC BY 2.0", page)

    def test_restart_replaces_both_previous_bmw_photos_and_preserves_its_price(self):
        for old_image in (
            "d/df/BMW_i3_front.jpg/960px-BMW_i3_front.jpg",
            "0/01/BMW-i3-Side.JPG/960px-BMW-i3-Side.JPG",
        ):
            with self.subTest(old_image=old_image):
                with closing(sqlite3.connect(self.database)) as connection, connection:
                    connection.execute(
                        """
                        UPDATE cars SET image = ?, image_author = 'Tidligere fotograf',
                            source_url = 'https://commons.wikimedia.org/wiki/File:Old.jpg',
                            license_name = 'CC0 1.0',
                            license_url = 'https://creativecommons.org/publicdomain/zero/1.0/',
                            price = 100000
                        WHERE make = 'BMW' AND model = 'i3'
                        """,
                        ("https://thumb.wikimedia.org/wikipedia/commons/thumb/" + old_image,),
                    )

                page = create_app(self.config).test_client().get("/?make=BMW&model=i3").text
                self.assertIn('/960px-BMW_i3_%289776269723%29.jpg"', page)
                self.assertIn("Rutger van der Maar", page)
                self.assertIn('href="https://creativecommons.org/licenses/by/2.0/"', page)
                self.assertIn("Demopris: 100.000 kr.", page)
                self.assertNotIn(old_image, page)

    def test_restart_preserves_existing_data_without_duplicate_seeds(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("UPDATE cars SET image_author = 'Ny kreditering' WHERE make = 'Ford'")

        restarted = create_app(self.config).test_client()
        self.assertIn("Ny kreditering", restarted.get("/").get_data(as_text=True))
        with closing(sqlite3.connect(self.database)) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM cars").fetchone()[0], 18)

    def test_startup_adds_nine_cars_to_existing_nine_car_catalog(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("DELETE FROM cars WHERE id > 9")
            connection.execute("UPDATE cars SET price = 100000 WHERE id = 1")

        upgraded = create_app(self.config).test_client()
        self.assertIn("<p>Viser 18 af 18 biler</p>", upgraded.get("/").text)
        self.assertIn("Demopris: 100.000 kr.", upgraded.get("/cars/1").text)

    def test_seeded_cars_use_distinct_makes_and_photos(self):
        with closing(sqlite3.connect(self.database)) as connection:
            counts = connection.execute(
                "SELECT COUNT(DISTINCT make), COUNT(DISTINCT image), "
                "COUNT(DISTINCT source_url) FROM cars"
            ).fetchone()
        self.assertEqual(counts, (18, 18, 18))

    def test_insert_rejects_reused_makes_reused_photos_and_missing_specs(self):
        valid = {
            "make": "New make",
            "image": "new.jpg",
            "source": "https://example.com/new.jpg",
            "year": 2020,
            "price": 100000,
        }
        with closing(sqlite3.connect(self.database)) as connection:
            ford_source = connection.execute(
                "SELECT source_url FROM cars WHERE make = 'Ford'"
            ).fetchone()[0]
            for change in (
                {"make": " ford "},
                {"image": "ford-mustang-mach-e.jpg"},
                {"source": ford_source},
                {"image": ""},
                {"year": None},
                {"price": None},
            ):
                with self.subTest(change=change), self.assertRaises(sqlite3.IntegrityError):
                    connection.execute(
                        """
                        INSERT INTO cars (make, model, image, image_author, source_url,
                                          license_name, license_url, year, price)
                        VALUES (:make, 'New model', :image, 'Photographer', :source,
                                'CC0 1.0', 'https://creativecommons.org/publicdomain/zero/1.0/',
                                :year, :price)
                        """,
                        {**valid, **change},
                    )

    def test_empty_catalog_has_a_message(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("DELETE FROM cars")
        page = self.client.get("/").text
        self.assertIn("Der er endnu ingen biler", page)
        self.assertIn("<p>Viser 0 af 0 biler</p>", page)

    def test_count_updates_with_make_filter_and_when_it_is_cleared(self):
        for selected_make, expected in (("", 18), ("Ford", 1), ("", 18)):
            with self.subTest(selected_make=selected_make):
                page = self.client.get("/", query_string={"make_filter": selected_make}).text
                self.assertIn(f"<p>Viser {expected} af 18 biler</p>", page)
                self.assertEqual(page.count('class="car-card"'), expected)

    def test_count_uses_singular_for_a_one_car_catalog(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("DELETE FROM cars WHERE make != 'Ford'")
        self.assertIn("<p>Viser 1 af 1 bil</p>", self.client.get("/").text)

    def test_search_fields_and_blank_filters(self):
        page = self.client.get("/", query_string={"make": "", "model": "  "}).text
        self.assertIn('<label for="make">Bilmærke', page)
        self.assertIn('<label for="model">Model', page)
        self.assertEqual(page.count('class="car-card"'), 18)
        self.assertIn("<p>Viser 18 af 18 biler</p>", page)

    def test_search_matches_partial_make_or_model_and_ignores_case(self):
        for filters, car in (
            ({"make": " fOR "}, "Ford Mustang Mach-E"),
            ({"model": "iOnIq"}, "Hyundai IONIQ 5"),
            ({"make": "TOY", "model": "yaris"}, "Toyota Yaris TS"),
        ):
            with self.subTest(filters=filters):
                page = self.client.get("/", query_string=filters).text
                self.assertEqual(page.count('class="car-card"'), 1)
                self.assertIn(f'alt="{car}"', page)
                self.assertIn("<p>Viser 1 af 18 biler</p>", page)

    def test_search_requires_both_filters_to_match_and_treats_wildcards_literally(self):
        for filters in ({"make": "Ford", "model": "Yaris"}, {"make": "%"}):
            with self.subTest(filters=filters):
                page = self.client.get("/", query_string=filters).text
                self.assertNotIn('class="car-card"', page)
                self.assertIn("<p>Viser 0 af 18 biler</p>", page)
                self.assertIn("Ingen biler matcher din søgning.", page)

    def test_search_uses_current_sqlite_data_and_matches_unicode_case(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute(
                "UPDATE cars SET model = ? WHERE make = ?", ("Ændret model", "Ford")
            )
        page = self.client.get("/", query_string={"model": "ændret"}).text
        self.assertEqual(page.count('class="car-card"'), 1)
        self.assertIn('alt="Ford Ændret model"', page)

    def test_search_uses_the_homepage_route(self):
        self.assertEqual(self.client.get("/search").status_code, 404)

    def test_make_filter_lists_distinct_catalog_makes_and_matches_exactly(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("UPDATE cars SET make = 'Ford' WHERE id = 2")
            connection.execute("UPDATE cars SET make = 'Ford Performance' WHERE id = 3")

        page = self.client.get("/", query_string={"make_filter": "Ford"}).text
        self.assertIn('<select id="make-filter" name="make_filter">', page)
        self.assertEqual(page.count('<option value="Ford"'), 1)
        self.assertIn('<option value="Ford" selected>Ford</option>', page)
        self.assertIn('<option value="Ford Performance">Ford Performance</option>', page)
        self.assertEqual(re.findall(r'href="/cars/(\d+)"', page), ["2", "1"])

    def test_make_filter_combines_with_search_and_sort(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.executemany(
                "UPDATE cars SET make = ?, model = ?, price = ? WHERE id = ?",
                [
                    ("Ford", "EV A", 300000, 1),
                    ("Ford", "EV B", 200000, 2),
                    ("Ford Performance", "EV C", 100000, 3),
                ],
            )

        filters = {"make": "for", "model": "ev", "sort": "price-asc"}
        for selected_make, expected in (("Ford", ["2", "1"]), ("", ["3", "2", "1"])):
            with self.subTest(selected_make=selected_make):
                page = self.client.get(
                    "/", query_string={**filters, "make_filter": selected_make}
                ).text
                self.assertEqual(re.findall(r'href="/cars/(\d+)"', page), expected)
                self.assertIn('name="make" type="search" value="for"', page)
                self.assertIn('name="model" type="search" value="ev"', page)
                self.assertIn('<option value="price-asc" selected>', page)
                if not selected_make:
                    self.assertIn('<option value="" selected>Alle bilmærker</option>', page)

        for search in ({"make": "Performance"}, {"model": "EV C"}):
            with self.subTest(search=search):
                page = self.client.get("/", query_string={**search, "make_filter": "Ford"}).text
                self.assertNotIn('class="car-card"', page)
                self.assertIn("Ingen biler matcher din søgning.", page)

    def test_sort_orders_cars_by_numeric_price_and_year(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.executemany(
                "UPDATE cars SET price = ?, year = ? WHERE id = ?",
                [(100000, 2022, 1), (90000, 2024, 2), (200000, 2019, 3)],
            )
            connection.execute("DELETE FROM cars WHERE id > 3")

        for sort, expected in (
            ("price-asc", ["2", "1", "3"]),
            ("price-desc", ["3", "1", "2"]),
            ("year-asc", ["3", "1", "2"]),
            ("year-desc", ["2", "1", "3"]),
        ):
            with self.subTest(sort=sort):
                page = self.client.get("/", query_string={"sort": sort}).text
                self.assertIn(f'<option value="{sort}" selected>', page)
                self.assertEqual(re.findall(r'href="/cars/(\d+)"', page), expected)

    def test_seeded_demo_prices_are_used_for_sorting(self):
        with closing(sqlite3.connect(self.database)) as connection:
            self.assertEqual(
                connection.execute("SELECT make, model, price FROM cars WHERE id <= 3 ORDER BY make").fetchall(),
                [
                    ("Ford", "Mustang Mach-E", 349995),
                    ("Hyundai", "IONIQ 5", 329995),
                    ("Toyota", "Yaris TS", 79995),
                ],
            )

        for sort, expected in (
            ("price-asc", ["5", "3", "15", "11", "7", "4", "16", "17", "12", "14", "18", "9", "13", "10", "8", "2", "6", "1"]),
            ("price-desc", ["1", "6", "2", "8", "10", "13", "9", "18", "14", "12", "17", "16", "4", "11", "7", "15", "3", "5"]),
        ):
            with self.subTest(sort=sort):
                page = self.client.get("/", query_string={"sort": sort}).text
                self.assertEqual(re.findall(r'href="/cars/(\d+)"', page), expected)

    def test_oldest_first_combines_with_search_and_exact_make_filter(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.executemany(
                "UPDATE cars SET make = ?, model = ?, year = ? WHERE id = ?",
                [
                    ("Ford", "EV A", 2024, 1),
                    ("Ford", "EV B", 2020, 2),
                    ("Ford Performance", "EV C", 2018, 3),
                ],
            )
            connection.execute(
                """
                INSERT INTO cars (make, model, image, image_author, source_url,
                                  license_name, license_url, year, price)
                SELECT 'Other make', 'Other', 'other.jpg', image_author,
                       'https://example.com/other.jpg', license_name, license_url, 2017, price
                FROM cars WHERE id = 1
                """
            )

        response = self.client.get(
            "/",
            query_string={"make": "for", "model": "ev", "make_filter": "Ford", "sort": "year-asc"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(re.findall(r'href="/cars/(\d+)"', response.text), ["2", "1"])

    def test_seeded_cars_sort_by_production_start_year(self):
        response = self.client.get("/", query_string={"sort": "year-asc"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(re.findall(r'href="/cars/(\d+)"', response.text), ["7", "3", "5", "15", "4", "13", "16", "10", "14", "17", "9", "11", "1", "12", "18", "8", "2", "6"])

    def test_restart_corrects_previous_seed_years(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("UPDATE cars SET year = 2021 WHERE id <= 3")
            connection.execute("UPDATE cars SET price = 100000 WHERE make = 'Ford'")

        restarted = create_app(self.config).test_client()
        response = restarted.get("/", query_string={"sort": "year-asc"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(re.findall(r'href="/cars/(\d+)"', response.text), ["7", "3", "5", "15", "4", "13", "16", "10", "14", "17", "9", "11", "1", "12", "18", "8", "2", "6"])
        with closing(sqlite3.connect(self.database)) as connection:
            self.assertEqual(
                connection.execute("SELECT id, year, price FROM cars WHERE id <= 3 ORDER BY id").fetchall(),
                [(1, 2020, 100000), (2, 2021, 329995), (3, 2001, 79995)],
            )

    def test_restart_fills_missing_demo_price_and_year_independently(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("UPDATE cars SET year = 2022, price = NULL WHERE make = 'Ford'")
            connection.execute("UPDATE cars SET year = NULL, price = 100000 WHERE make = 'Hyundai'")

        create_app(self.config)

        with closing(sqlite3.connect(self.database)) as connection:
            self.assertEqual(
                connection.execute("SELECT make, year, price FROM cars WHERE id <= 3 ORDER BY make").fetchall(),
                [("Ford", 2022, 349995), ("Hyundai", 2021, 100000), ("Toyota", 2001, 79995)],
            )

    def test_sort_applies_to_search_matches_and_keeps_unknown_values_last(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.executemany(
                "UPDATE cars SET make = ?, model = ?, price = ?, year = ? WHERE id = ?",
                [
                    ("Match", "EV A", 200000, 2023, 1),
                    ("Match", "EV B", 100000, 2020, 2),
                    ("Match", "EV C", None, None, 3),
                ],
            )
            connection.execute(
                """
                INSERT INTO cars (make, model, image, image_author, source_url,
                                  license_name, license_url, year, price)
                SELECT 'Excluded make', 'Excluded', 'excluded.jpg', image_author,
                       'https://example.com/excluded.jpg', license_name, license_url, year, price
                FROM cars WHERE id = 1
                """
            )

        for sort, expected in (
            ("price-asc", ["2", "1", "3"]),
            ("price-desc", ["1", "2", "3"]),
            ("year-asc", ["2", "1", "3"]),
            ("year-desc", ["1", "2", "3"]),
            ("price; invalid SQL", ["1", "2", "3"]),
        ):
            with self.subTest(sort=sort):
                page = self.client.get(
                    "/", query_string={"make": " match ", "model": "ev", "sort": sort}
                ).text
                self.assertEqual(re.findall(r'href="/cars/(\d+)"', page), expected)
                self.assertIn("<p>Viser 3 af 19 biler</p>", page)

    def test_catalog_links_to_each_cars_details_and_back(self):
        overview = self.client.get("/").text
        with closing(sqlite3.connect(self.database)) as connection:
            cars = connection.execute("SELECT id, make, model, image, year FROM cars").fetchall()

        for car_id, make, model, image, year in cars:
            with self.subTest(car_id=car_id):
                path = f"/cars/{car_id}"
                self.assertIn(f'href="{path}"', overview)
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn(f"<h1>{make} {model}</h1>", response.text)
                self.assertIn(f"Årgang: {year}", response.text)
                image_url = image if image.startswith("https://") else f"/static/images/{image}"
                self.assertIn(f'src="{image_url}"', response.text)
                self.assertIn('href="/static/style.css"', response.text)
                self.assertIn(
                    '<a class="back-link" href="/">Tilbage til biloversigten</a>', response.text
                )

    def test_unknown_car_returns_404(self):
        for path in ("/cars/999", "/cars/invalid", "/cars/9223372036854775808"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)

    def test_startup_adds_sort_columns_to_legacy_catalog_and_preserves_values(self):
        legacy_database = self.database.with_name("legacy.sqlite3")
        with closing(sqlite3.connect(legacy_database)) as connection:
            connection.executescript(
                """
                CREATE TABLE cars (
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
                INSERT INTO cars VALUES
                    (42, 'Ford', 'Mustang Mach-E', 'ford-mustang-mach-e.jpg',
                     'Eksisterende fotograf', 'https://example.com/photo', 'CC BY-SA 4.0',
                     'https://creativecommons.org/licenses/by-sa/4.0/');
                """
            )
        config = {**self.config, "DATABASE": legacy_database}
        legacy_client = create_app(config).test_client()
        page = legacy_client.get("/cars/42").text
        self.assertIn("Årgang: 2020", page)
        self.assertIn("Eksisterende fotograf", page)

        with closing(sqlite3.connect(legacy_database)) as connection, connection:
            price = connection.execute("SELECT price FROM cars WHERE id = 42").fetchone()
            self.assertEqual(price, (349995,))
            connection.execute("UPDATE cars SET year = 2022, price = 100000 WHERE id = 42")
        restarted = create_app(config).test_client()
        self.assertIn("Årgang: 2022", restarted.get("/cars/42").text)
        with closing(sqlite3.connect(legacy_database)) as connection:
            price = connection.execute("SELECT price FROM cars WHERE id = 42").fetchone()
            self.assertEqual(price, (100000,))
