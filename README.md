# Carshop

Aplikacja sklepu internetowego napisana w Django. Zawiera katalog produktow,
koszyk i obsluge zamowien, konta uzytkownikow oraz osobne sekcje zwiazane
z Allegro i OLX.

## Wymagania

- Python 3
- Django 4.2 oraz pakiety `django-extensions`, `django-crispy-forms`,
  `crispy-bootstrap5`, `Pillow`, `requests` i `python-dotenv`

Repozytorium nie zawiera `requirements.txt`, dlatego zaleznosci trzeba
zainstalowac samodzielnie w srodowisku wirtualnym.

## Uruchomienie (Windows)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "Django>=4.2,<5" django-extensions django-crispy-forms crispy-bootstrap5 Pillow requests python-dotenv
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    python -c "from dotenv import set_key; from secrets import token_urlsafe; set_key('.env', 'DJANGO_SECRET_KEY', token_urlsafe(48))"
}
python manage.py migrate
python manage.py runserver
```

Aplikacja bedzie dostepna pod `http://127.0.0.1:8000/`. Django uzywa
SQLite; do panelu administracyjnego mozna utworzyc konto poleceniem
`python manage.py createsuperuser`.

## Konfiguracja

Ustawienia sa wczytywane z pliku `.env`; zmienne systemowe maja przed nim
pierwszenstwo. Plik `.env` jest ignorowany przez Git i nie nalezy go publikowac.
`DJANGO_SECRET_KEY` jest wymagany; nowy klucz uniewaznia istniejace sesje.
W produkcji ustaw `DJANGO_DEBUG=False` oraz odpowiednia, oddzielona przecinkami
liste hostow w `DJANGO_ALLOWED_HOSTS`.

W `.env` uzupelnij dane aplikacji `ALLEGRO_CLIENT_ID`, `ALLEGRO_CLIENT_SECRET`,
`OLX_CLIENT_ID` i `OLX_CLIENT_SECRET`, a takze adresy `ALLEGRO_SITE_URL`
i `OLX_SITE_URL` dostepne dla odpowiednich serwisow. Domyslnie Allegro
uzywa sandboxa; ustaw `ALLEGRO_ENV=production`, aby wybrac produkcje.
