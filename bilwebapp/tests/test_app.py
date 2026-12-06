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

    def test_homepage_renders_seeded_cars_and_local_images(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        for car in ("Ford Mustang Mach-E", "Hyundai IONIQ 5", "Toyota Yaris TS"):
            self.assertIn(f'alt="{car}"', response.get_data(as_text=True))

        with closing(sqlite3.connect(self.database)) as connection:
            filenames = connection.execute("SELECT image FROM cars").fetchall()

        self.assertEqual(len(filenames), 3)
        for (filename,) in filenames:
            with self.subTest(filename=filename):
                with self.client.get(f"/static/images/{filename}") as image:
                    self.assertEqual(image.status_code, 200)
                    self.assertEqual(image.mimetype, "image/jpeg")
                    self.assertTrue(image.data.startswith(b"\xff\xd8"))

    def test_catalog_reflects_database_changes(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute(
                "UPDATE cars SET model = ? WHERE make = ?", ("Ændret model", "Ford")
            )
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("Ændret model", page)
        self.assertNotIn(">Mustang Mach-E<", page)

    def test_restart_preserves_existing_data_without_duplicate_seeds(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("UPDATE cars SET image_author = 'Ny kreditering' WHERE make = 'Ford'")

        restarted = create_app(self.config).test_client()
        self.assertIn("Ny kreditering", restarted.get("/").get_data(as_text=True))
        with closing(sqlite3.connect(self.database)) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM cars").fetchone()[0], 3)

    def test_empty_catalog_has_a_message(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("DELETE FROM cars")
        self.assertIn("Der er endnu ingen biler", self.client.get("/").get_data(as_text=True))

    def test_later_issue_routes_are_absent(self):
        for path in ("/search", "/cars/1"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)
