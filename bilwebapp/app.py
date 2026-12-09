import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, abort, render_template, request

PROJECT_DIR = Path(__file__).resolve().parent
SORT_OPTIONS = {
    "": ("Mærke og model", "make, model"),
    "price-asc": ("Pris – billigste først", "price ASC NULLS LAST, make, model"),
    "price-desc": ("Pris – dyreste først", "price DESC NULLS LAST, make, model"),
    "year-desc": ("Årgang – nyeste først", "year DESC NULLS LAST, make, model"),
    "year-asc": ("Årgang – ældste først", "year ASC NULLS LAST, make, model"),
}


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
            columns = {row[1] for row in connection.execute("PRAGMA table_info(cars)")}
            if columns:
                for column in ("year", "price"):
                    if column not in columns:
                        connection.execute(f"ALTER TABLE cars ADD COLUMN {column} INTEGER")
        connection.executescript((PROJECT_DIR / "catalog.sql").read_text(encoding="utf-8"))

    @app.get("/")
    def index():
        make = request.args.get("make", "").strip()
        model = request.args.get("model", "").strip()
        make_filter = request.args.get("make_filter", "")
        sort = request.args.get("sort", "")
        if sort not in SORT_OPTIONS:
            sort = ""
        _, order_by = SORT_OPTIONS[sort]
        with closing(sqlite3.connect(database)) as connection:
            connection.row_factory = sqlite3.Row
            connection.create_function("casefold", 1, str.casefold)
            connection.execute("BEGIN")
            total_cars = connection.execute("SELECT COUNT(*) FROM cars").fetchone()[0]
            makes = [
                row["make"]
                for row in connection.execute("SELECT DISTINCT make FROM cars ORDER BY make")
            ]
            cars = connection.execute(
                f"""
                SELECT * FROM cars
                WHERE instr(casefold(make), ?) > 0
                  AND instr(casefold(model), ?) > 0
                  AND (? = '' OR make = ?)
                ORDER BY {order_by}
                """,
                (make.casefold(), model.casefold(), make_filter, make_filter),
            ).fetchall()
        return render_template(
            "index.html",
            cars=cars,
            total_cars=total_cars,
            make=make,
            model=model,
            makes=makes,
            make_filter=make_filter,
            sort=sort,
            sort_options=SORT_OPTIONS,
        )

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
