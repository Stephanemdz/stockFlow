# StockFlow

StockFlow is a small stock management REST API written in Python with FastAPI. It lets you create, list, read and delete products, and withdraw units from stock.

The project is intentionally simple: products are kept **in memory**, there is no database, no authentication and no graphical interface.

## Contents

1. [Prerequisites](#1-prerequisites)
2. [Installation](#2-installation)
3. [Run the application](#3-run-the-application)
4. [Endpoints](#4-endpoints)
5. [Request examples](#5-request-examples)
6. [Run the tests](#6-run-the-tests)
7. [Environment variables](#7-environment-variables)
8. [Commit messages](#8-commit-messages)
9. [Project structure](#9-project-structure)
10. [Limits of the in-memory storage](#10-limits-of-the-in-memory-storage)

## 1. Prerequisites

- **Python 3.12**: check with `python3.12 --version` (macOS/Linux) or `py -3.12 --version` (Windows);
- **pip** (shipped with Python);
- **Git**.

Run all the commands below **from the project root folder**, the one that contains this README.

## 2. Installation

### Create and activate a virtual environment

macOS / Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

Once the environment is active, the prompt starts with `(.venv)`. Activate it **in every new terminal**. To leave it, type `deactivate`.

> If PowerShell answers that running scripts is disabled, run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`, then activate the environment again.

### Install the dependencies

```bash
python -m pip install -r requirements.txt
```

### Install the commit-msg hook

```bash
pre-commit install
```

This enables the Git hook that checks commit messages (see [section 8](#8-commit-messages)). Run it once after each `git clone`.

## 3. Run the application

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

- `app.main:app` refers to the `app` object in `app/main.py`;
- `--host 0.0.0.0` accepts connections from other machines, not only from yours.

The API answers on <http://localhost:8000>. Stop the server with `Ctrl+C`.

With the server running, open the **Swagger** documentation at <http://localhost:8000/docs>. Click a route, then **Try it out** and **Execute** to send a real request.

## 4. Endpoints

| Method   | Route            | Purpose                             | Success | Errors     |
|----------|------------------|-------------------------------------|---------|------------|
| `GET`    | `/health`        | Check that the API is running       | 200     |            |
| `GET`    | `/version`       | Application name and version        | 200     |            |
| `GET`    | `/products`      | List the products                   | 200     |            |
| `GET`    | `/products/{id}` | Read a product                      | 200     | 404, 422   |
| `POST`   | `/products`      | Create a product                    | 201     | 422        |
| `POST`   | `/products/{id}/withdraw` | Withdraw units from stock | 200 | 404, 409, 422 |
| `DELETE` | `/products/{id}` | Delete a product (no response body) | 204     | 404, 422   |

- `404`: the product does not exist;
- `409`: the requested quantity exceeds the available stock. The stock stays unchanged;
- `422`: the data sent is invalid (the `detail` field of the response explains why).

A product looks like this:

```json
{"id": 1, "name": "MacBook Pro", "quantity": 10}
```

- `id` is generated automatically (1, 2, 3…). The id of a deleted product is not reused while the application is running;
- `name` is stripped of leading and trailing spaces, then must contain between 1 and 100 characters;
- `quantity` is an integer greater than or equal to 0.

To withdraw stock, send `{"quantity": 3}` to `POST /products/{id}/withdraw`.
The quantity must be a positive JSON integer. A missing value, `null`, zero,
negative numbers, decimals, strings and booleans return `422` without changing stock.
The response contains the updated product. Withdrawing all remaining units leaves
the product available with `quantity` set to `0`.

## 5. Request examples

### macOS / Linux

```bash
# API status
curl http://localhost:8000/health
# {"status":"ok"}

# Version
curl http://localhost:8000/version
# {"name":"StockFlow","version":"1.0.0"}

# Create a product
curl -X POST http://localhost:8000/products \
  -H "Content-Type: application/json" \
  -d '{"name": "MacBook Pro", "quantity": 10}'
# {"id":1,"name":"MacBook Pro","quantity":10}

# List the products
curl http://localhost:8000/products
# [{"id":1,"name":"MacBook Pro","quantity":10}]

# Withdraw 3 units
curl -X POST http://localhost:8000/products/1/withdraw \
  -H "Content-Type: application/json" \
  -d '{"quantity": 3}'
# {"id":1,"name":"MacBook Pro","quantity":7}

# Verify the remaining stock
curl http://localhost:8000/products/1
# {"id":1,"name":"MacBook Pro","quantity":7}

# Delete a product (-i shows the HTTP status: 204 No Content)
curl -i -X DELETE http://localhost:8000/products/1

# Unknown product: 404
curl -i http://localhost:8000/products/999
# {"detail":"Product 999 not found"}

# Negative quantity: 422
curl -i -X POST http://localhost:8000/products \
  -H "Content-Type: application/json" \
  -d '{"name": "MacBook Pro", "quantity": -1}'
```

### Windows PowerShell

```powershell
# API status
Invoke-RestMethod http://localhost:8000/health

# Create a product
Invoke-RestMethod -Method Post -Uri http://localhost:8000/products `
  -ContentType "application/json" -Body '{"name": "MacBook Pro", "quantity": 10}'

# List the products
Invoke-RestMethod http://localhost:8000/products

# Withdraw 3 units
Invoke-RestMethod -Method Post -Uri http://localhost:8000/products/1/withdraw `
  -ContentType "application/json" -Body '{"quantity": 3}'

# Verify the remaining stock
Invoke-RestMethod http://localhost:8000/products/1

# Delete a product
Invoke-RestMethod -Method Delete -Uri http://localhost:8000/products/1
```

## 6. Run the tests

With the virtual environment active:

```bash
python -m pytest -v
```

The tests call the API with FastAPI's `TestClient`, **without starting a server**. Before each test, a fixture empties the storage and resets the id counter, so the tests do not depend on each other.

## 7. Environment variables

The application works **without any configuration**. Two optional variables change the name and version returned by `/version` and shown in `/docs`:

| Variable      | Default value |
|---------------|---------------|
| `APP_NAME`    | `StockFlow`   |
| `APP_VERSION` | `1.0.0`       |

They are read **when the server starts**: restart it after changing them.

macOS / Linux, for a single command:

```bash
APP_NAME="StockFlow Demo" APP_VERSION=1.0.0-demo uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Windows PowerShell, for the current terminal:

```powershell
$env:APP_NAME = "StockFlow Demo"
$env:APP_VERSION = "1.0.0-demo"
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

To go back to the default values in PowerShell: `Remove-Item Env:APP_NAME, Env:APP_VERSION`.

## 8. Commit messages

Commit messages must follow the [Conventional Commits](https://www.conventionalcommits.org/) convention:

```
type(optional scope): short description
```

Allowed types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.

Examples:

```bash
git commit -m "feat: add product listing"
git commit -m "fix(store): reset id counter"
git commit -m "docs: clarify installation steps"
```

Once the hook is installed, a message that does not follow the convention is **rejected** and the commit is not created. Fix the message and commit again. The first commit takes a little longer and needs an internet connection, because pre-commit downloads the hook.

## 9. Project structure

```
stockFlow/
├── app/
│   ├── __init__.py          makes app/ a Python package
│   ├── main.py              FastAPI configuration and HTTP routes
│   ├── models.py            Pydantic models and validation
│   └── store.py             in-memory storage and id generation
├── tests/
│   ├── __init__.py
│   └── test_api.py          automated tests
├── requirements.txt         pinned dependencies
├── pytest.ini               pytest configuration
├── .gitignore               files ignored by Git
├── .pre-commit-config.yaml  Git hook checking commit messages
└── README.md
```

The routes never access the data directly: they only use the methods of the store.

## 10. Limits of the in-memory storage

- **Data disappears on restart.** All the products are lost when the server stops, and ids start again from 1.
- **One server process only.** Each process has its own memory. Do not use Uvicorn's `--workers` option: each process would have its own product list and the responses would be inconsistent.

## Livraison et déploiement (v1.1.0)

La configuration de la version `1.1.0` est séparée de la version stable (`docker-compose.yml`) via le fichier `docker-compose.1.1.0.yml`.

### Déployer StockFlow 1.1.0
1. Mettre à jour la branche `main` et construire l'image :
   ```bash
   git checkout main && git pull origin main
   docker build -t stockflow:1.1.0 .
   ```
2. Arrêter la version précédente (sans supprimer les images) et démarrer la 1.1.0 :
   ```bash
   docker compose down
   docker compose -f docker-compose.release.yml up -d
   ```

### Revenir à la version stable
```bash
docker compose -f docker-compose.release.yml down
docker compose up -d
```
