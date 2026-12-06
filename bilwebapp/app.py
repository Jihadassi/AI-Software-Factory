import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, render_template, request

PROJECT_DIR = Path(__file__).resolve().parent


def create_app(test_config=None):
    app = Flask(__name__, instance_path=str(PROJECT_DIR / "instance"))
    app.config.from_mapping(DATABASE=Path(app.instance_path) / "cars.sqlite3")
    if test_config is not None:
        app.config.update(test_config)

    database = Path(app.config["DATABASE"])
    database.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database)) as connection:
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

    return app
