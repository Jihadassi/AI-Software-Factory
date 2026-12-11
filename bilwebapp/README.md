# Biloversigt

Kør fra repositoryets rod med Python 3.10 eller nyere.

```sh
python3 -m venv bilwebapp/.venv
source bilwebapp/.venv/bin/activate
python -m pip install -r bilwebapp/requirements.txt
python -m flask --app bilwebapp.app run
```

Åbn http://127.0.0.1:5000 i en almindelig browser. Flask opretter databasen
`bilwebapp/instance/cars.sqlite3` fra `catalog.sql` ved start og bevarer
eksisterende poster. Billederne serveres lokalt eller hentes fra Wikimedia Commons.
Fotograf, kilde og licens er angivet ved hvert foto. Billederne er skaleret og kan
beskæres i oversigten. Årgangen angiver modellens produktionsstart, og priserne er
demopriser i danske kroner.

Produktionsstart for de seks nye modeller er dokumenteret af
[BMW](https://www.youtube.com/watch?v=T3eh9y5jIXY),
[Fiat](https://www.media.stellantis.com/em-en/fiat/press/the-500-family-grows-new-500l-living-and-500l-trekking),
[Kia](https://worldwide.kia.com/en/brand/our-brand/heritage/vehicles/ev6),
[Mazda](https://news.mazdausa.com/2016-04-24-Mazda-Produces-One-Millionth-Mazda-MX-5),
[Škoda](https://www.skoda-storyboard.com/en/press-releases/skoda-auto-launches-series-production-of-the-enyaq-iv-at-its-main-plant-in-mlada-boleslav/)
og [Volkswagen](https://www.volkswagen-newsroom.com/en/press-releases/volkswagen-initiates-system-changeover-to-e-mobility-production-of-the-id3-starts-in-zwickau-5529).

Kør testene fra repositoryets rod med det virtuelle miljø aktivt.

```sh
python -m unittest discover -s bilwebapp/tests -v
```
