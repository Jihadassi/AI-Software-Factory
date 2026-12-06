import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, abort, render_template, request

PROJECT_DIR = Path(__file__).resolve().parent


def create_app(test_config=None):
    app = Flask(__name__, instance_path=str(PROJECT_DIR / "instance"))
    app.config.from_mapping(DATABASE=Path(app.instance_path) / "cars.sqlite3")
    if test_config is not None:
        app.config.update(test_config)

    database = Path(app.config["DATABASE"])
    database.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database)) as connection:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            columns = connection.execute("PRAGMA table_info(cars)").fetchall()
            if columns and "year" not in {column[1] for column in columns}:
                connection.execute("ALTER TABLE cars ADD COLUMN year INTEGER")
        connection.executescript((PROJECT_DIR / "catalog.sql").read_text(encoding="utf-8"))

    @app.get("/")
    def index():
        make = request.args.get("make", "").strip()
        model = request.args.get("model", "").strip()
        with closing(sqlite3.connect(database)) as connection:
            connection.row_factory = sqlite3.Row
            connection.create_function("casefold", 1, str.casefold)
            cars = connection.execute(
                """
                SELECT * FROM cars
                WHERE instr(casefold(make), ?) > 0
                  AND instr(casefold(model), ?) > 0
                ORDER BY make, model
                """,
                (make.casefold(), model.casefold()),
            ).fetchall()
        return render_template("index.html", cars=cars, make=make, model=model)

    @app.get("/cars/<int(signed=True):car_id>")
    def car_detail(car_id):
        if not -(2**63) <= car_id < 2**63:
            abort(404)
        with closing(sqlite3.connect(database)) as connection:
            connection.row_factory = sqlite3.Row
            car = connection.execute("SELECT * FROM cars WHERE id = ?", (car_id,)).fetchone()
        if car is None:
            abort(404)
        return render_template("car_detail.html", car=car)

    return app
