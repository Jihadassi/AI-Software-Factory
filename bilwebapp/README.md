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
eksisterende poster. Billederne serveres lokalt. Fotograf, kilde og licens er
angivet ved hvert foto. Lokale kopier er skaleret og kan beskæres i oversigten.

Kør testene fra repositoryets rod med det virtuelle miljø aktivt.

```sh
python -m unittest discover -s bilwebapp/tests -v
```
