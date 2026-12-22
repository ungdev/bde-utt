# Site BDE (Django)

Application Django du BDE, avec :

- front public (`showcase`)
- espace membres (`members`)
- administration Django (URL configurable)
- authentification OIDC (`mozilla-django-oidc`)
- base de données MySQL/MariaDB

## Stack technique

- Python 3.15
- Django 5.2
- MySQL/MariaDB (`mysqlclient`)
- Gunicorn
- Docker + Docker Compose

## Prérequis

### Pour un lancement local (sans Docker)

- Python 3.15+
- [`uv`](https://docs.astral.sh/uv/) pour la gestion de l'environnement Python (optionnel)
- MySQL ou MariaDB en local
- Outils de compilation (Linux) : `build-essential`, `pkg-config`, `default-libmysqlclient-dev`

### Pour un lancement Docker

- Docker
- Docker Compose (plugin `docker compose`)
- Une base MySQL/MariaDB accessible depuis le conteneur web

> Important : le `docker-compose.yaml` actuel **ne démarre que le service web**.
> La base est attendue sur l'hôte via `host.docker.internal:3306`.

## Configuration `.env`

Copier l'exemple :

```bash
cp .env.example .env
```

Variables principales (configuration locale) :

```dotenv
DEBUG=True
DEV_MODE=True

SECRET_KEY=change-me
ADMIN_URL=admin/

ALLOWED_HOSTS=localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
CSRF_COOKIE_SECURE=False
SESSION_COOKIE_SECURE=False

DB_NAME=bde
DB_USER=bdeuser
DB_PASSWORD=your_password
DB_HOST=127.0.0.1
DB_PORT=3306

# OIDC (optionnel en local selon votre besoin)
OIDC_OP_DISCOVERY_ENDPOINT=https://idp.example/.well-known/openid-configuration
OIDC_RP_CLIENT_ID=
OIDC_RP_CLIENT_SECRET=
OIDC_RP_SIGN_ALGO=RS256
OIDC_RP_SCOPES=openid email profile
```

`OIDC_OP_DISCOVERY_ENDPOINT` est l’unique URL du fournisseur à configurer : l’URL complète du document `/.well-known/openid-configuration`. Le site en extrait les URLs d’autorisation, de jeton, de profil utilisateur et de clés JWKS. L’identifiant et le secret du client restent requis; les scopes par défaut sont `openid email profile` et l’algorithme par défaut est `RS256`.

En production, définir `DEBUG=False`, `DEV_MODE=False`, `ALLOWED_HOSTS` avec les seuls noms d’hôtes du site et `CSRF_TRUSTED_ORIGINS` avec leurs origines HTTPS. La configuration refuse les hôtes vides ou `*` et impose les cookies sécurisés, la redirection HTTPS et HSTS. Le proxy TLS doit transmettre `X-Forwarded-Proto: https`. HSTS n’inclut pas les sous-domaines et n’active pas le preload tant que la couverture HTTPS de tous les sous-domaines n’est pas confirmée.

## Configuration en DB

Dans la table `Setting`, les paramètres suivants peuvent être renseignés:

- `google_calendar_src`: lien `src` pour l'iFrame Google Calendar de la page `/events` (affiché si renseigné)
- `google_calendar_mode`: configuration du mode de l'iFrame Google Calendar de la page `/events` (`WEEK`, `MONTH`...)

## Démarrage en local (sans Docker)

### 1) Créer l'environnement Python avec `uv`

[`uv`](https://docs.astral.sh/uv/) permet de créer l'environnement virtuel et d'installer
les dépendances du projet sans passer par `pip` directement.

Installer `uv`, puis créer un environnement Python 3.15 :

```bash
uv python install 3.15
uv venv --python 3.15 .venv
uv pip install --python .venv/bin/python -r requirements.txt
```

Avec ce mode, les commandes peuvent être exécutées directement avec :

```bash
uv run --python .venv/bin/python python manage.py migrate
uv run --python .venv/bin/python python manage.py runserver
```

Il est également possible d'activer l'environnement virtuel :

```bash
source .venv/bin/activate
```

Une installation classique avec `venv` reste disponible :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 2) Créer la base MySQL

```sql
CREATE DATABASE bde CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'bdeuser'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON bde.* TO 'bdeuser'@'localhost';
FLUSH PRIVILEGES;
```

### 3) Initialiser Django

```bash
python manage.py migrate
python -m bde.generate_robots
python manage.py createsuperuser
python manage.py runserver
```

À l’exécution de `migrate`, les pages et zones de texte Showcase manquantes sont créées automatiquement. Les zones vides sont préremplies avec le texte par défaut des templates, sans écraser les contenus déjà personnalisés. Le démarrage Docker applique le même comportement puisqu’il exécute aussi `migrate`.

Dans l’administration, les zones de texte sont modifiables depuis la fiche de leur page. Les membres et leurs profils se gèrent depuis les fiches utilisateur ou équipe, tandis que les listes de contacts et de partenaires proposent des modifications rapides.

Le groupe Django configuré par `OIDC_EDITOR_DJANGO_GROUP` reçoit les permissions d’édition des textes (`core.change_textarea` et `core.change_page`) lors des connexions OIDC des éditeurs.

Les modifications de contenu conservent une trace avant/après, visible dans l’administration sous « Journaux de modifications de texte ». Les éditeurs peuvent consulter ces journaux, mais ni les créer, ni les modifier, ni les supprimer.

Application disponible sur `http://127.0.0.1:8000`.

## Tests unitaires

Les tests utilisent Django `TestCase` et nécessitent une base MySQL/MariaDB accessible
avec les informations de connexion configurées dans `.env` ou dans les variables
d'environnement.

Après avoir installé les dépendances avec `uv`, exécuter toute la suite avec :

```bash
uv run --python .venv/bin/python python manage.py test --no-input --verbosity=2
```

La même commande avec l'environnement virtuel activé est :

```bash
python manage.py test --no-input --verbosity=2
```

Pour lancer uniquement les tests d'une application :

```bash
python manage.py test showcase
python manage.py test members
python manage.py test bde
python manage.py test auth
```

Avant de lancer les tests, la base doit autoriser Django à créer une base temporaire
du type `test_<DB_NAME>`. Exemple avec MariaDB :

```sql
CREATE DATABASE bde CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'testuser'@'localhost' IDENTIFIED BY 'testpass';
GRANT ALL PRIVILEGES ON *.* TO 'testuser'@'localhost' WITH GRANT OPTION;
FLUSH PRIVILEGES;
```

Le test crée et supprime automatiquement sa propre base `test_*`; il ne modifie pas
directement la base configurée dans `DB_NAME`.

Exemple de variables utilisées pour les tests :

```dotenv
SECRET_KEY=test-secret
DEBUG=False
ALLOWED_HOSTS=*
SESSION_COOKIE_SECURE=False
CSRF_COOKIE_SECURE=False

DB_NAME=bde
DB_USER=testuser
DB_PASSWORD=testpass
DB_HOST=127.0.0.1
DB_PORT=3306
```

La CI utilise MariaDB 11 et exécute les tests avec :

```bash
python manage.py test --no-input --verbosity=2
```

## Démarrage avec Docker Compose

### 1) Préparer `.env`

Pour la stack Docker actuelle, la base doit être joignable depuis le conteneur sur l'hôte :

```dotenv
DB_HOST=host.docker.internal
DB_PORT=3306
```

### 2) Lancer

```bash
docker compose up --build
```

Le conteneur exécute automatiquement :

- `python manage.py migrate`
- `python -m bde.generate_robots`
- `gunicorn bde.wsgi:application --bind 0.0.0.0:8000`

### 3) Arrêter

```bash
docker compose down
```

## Démarrage avec `docker run` (manuel)

```bash
docker build -t bde-app:0.1 .
docker run -p 8000:8000 --env-file .env --add-host=host.docker.internal:host-gateway bde-app:0.1
```

## Commandes utiles

```bash
# tests avec uv
uv run --python .venv/bin/python python manage.py test --no-input --verbosity=2

# tests avec le venv actif
python manage.py test --no-input --verbosity=2

# lint/type-check
pylint bde members showcase auth utils
uv run --python .venv/bin/python mypy --config-file mypy.ini .

# logs Docker
docker compose logs -f web
```

## Pre-commit

```bash
# depuis un shell avec le venv actif
pre-commit install
pre-commit run --all-files
```

Les hooks locaux utilisent le Python du projet (`.venv/bin/python`) pour les checks Django et `mypy`.

## Arborescence principale

- `bde/` : configuration Django (settings, urls, env)
- `showcase/` : pages publiques
- `members/` : pages et données membres
- `auth/` : backend OIDC personnalisé
- `templates/`, `static/`, `uploads/` : assets et médias

## Notes de fonctionnement

- `ADMIN_URL` est configurable via `.env` (ex: `admin/`, `secret-admin/`).
- Le fichier `robots.txt` est généré automatiquement au démarrage (`bde.generate_robots`).
- En `DEBUG=True`, les médias (`/uploads/`) sont servis par Django.
