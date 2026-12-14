# Carshop

Aplikacja sklepu internetowego napisana w Django. Zawiera katalog produktow,
koszyk i obsluge zamowien, konta uzytkownikow oraz osobne sekcje zwiazane
z Allegro i OLX.

## Wymagania

- Python 3
- Django 4.2 oraz pakiety `django-extensions`, `django-crispy-forms`,
  `crispy-bootstrap5`, `Pillow` i `requests`

Repozytorium nie zawiera `requirements.txt`, dlatego zaleznosci trzeba
zainstalowac samodzielnie w srodowisku wirtualnym.

## Uruchomienie (Windows)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "Django>=4.2,<5" django-extensions django-crispy-forms crispy-bootstrap5 Pillow requests
python manage.py migrate
python manage.py runserver
```

Aplikacja bedzie dostepna pod `http://127.0.0.1:8000/`. Django uzywa
SQLite; do panelu administracyjnego mozna utworzyc konto poleceniem
`python manage.py createsuperuser`.

## Allegro

Domyslnie uzywane jest srodowisko sandbox. Aby korzystac z produkcji, ustaw
zmienna srodowiskowa `ALLEGRO_ENV=production`; dla sandboxa mozna ustawic
`ALLEGRO_ENV=sandbox`. Dane aplikacji przekaz przez zmienne
`ALLEGRO_CLIENT_ID` i `ALLEGRO_CLIENT_SECRET`, odpowiednie dla wybranego
srodowiska. Nie zapisuj ich w repozytorium.
