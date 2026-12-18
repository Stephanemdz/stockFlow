import importlib

import pytest
from fastapi.testclient import TestClient

from app import main
from app.store import store


@pytest.fixture(autouse=True)
def empty_store():
    """Every test starts with an empty storage and an id counter set to 1."""
    store.reset()


@pytest.fixture
def client(monkeypatch):
    """API client using the default configuration.

    The variables are removed so that the tests do not depend on the machine.
    The module is reloaded because it reads them when it is imported.
    """
    monkeypatch.delenv("APP_NAME", raising=False)
    monkeypatch.delenv("APP_VERSION", raising=False)
    importlib.reload(main)
    return TestClient(main.app)


def create_product(client, name="MacBook Pro", quantity=10):
    response = client.post("/products", json={"name": name, "quantity": quantity})
    assert response.status_code == 201
    return response.json()


# --- System ------------------------------------------------------------------


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_default_version(client):
    response = client.get("/version")
    assert response.status_code == 200
    assert response.json() == {"name": "StockFlow", "version": "1.0.0"}


def test_version_uses_environment_variables(monkeypatch):
    monkeypatch.setenv("APP_NAME", "My Shop")
    monkeypatch.setenv("APP_VERSION", "9.9.9")
    importlib.reload(main)
    client = TestClient(main.app)

    assert client.get("/version").json() == {"name": "My Shop", "version": "9.9.9"}

    # The same values are shown in the Swagger documentation.
    info = client.get("/openapi.json").json()["info"]
    assert (info["title"], info["version"]) == ("My Shop", "9.9.9")


# --- Read --------------------------------------------------------------------


def test_list_is_empty_at_start(client):
    response = client.get("/products")
    assert response.status_code == 200
    assert response.json() == []


def test_get_existing_product(client):
    created = create_product(client)

    response = client.get(f"/products/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_product_returns_404(client):
    response = client.get("/products/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Product 999 not found"}


# --- Create ------------------------------------------------------------------


def test_create_product(client):
    response = client.post("/products", json={"name": "MacBook Pro", "quantity": 10})
    assert response.status_code == 201
    assert response.json() == {"id": 1, "name": "MacBook Pro", "quantity": 10}

    assert client.get("/products").json() == [response.json()]


def test_create_accepts_zero_quantity(client):
    created = create_product(client, quantity=0)
    assert created["quantity"] == 0


@pytest.mark.parametrize("quantity", [-1, 1.5, "10", None])
def test_create_rejects_invalid_quantity(client, quantity):
    response = client.post("/products", json={"name": "Mouse", "quantity": quantity})
    assert response.status_code == 422
    assert client.get("/products").json() == []


@pytest.mark.parametrize("name", ["", "   ", "a" * 101])
def test_create_rejects_invalid_name(client, name):
    response = client.post("/products", json={"name": name, "quantity": 10})
    assert response.status_code == 422
    assert client.get("/products").json() == []


def test_create_strips_spaces_before_checking_name_length(client):
    created = create_product(client, name="  " + "a" * 100 + "  ")
    assert created["name"] == "a" * 100


# --- Delete ------------------------------------------------------------------


def test_delete_product(client):
    created = create_product(client)

    response = client.delete(f"/products/{created['id']}")
    assert response.status_code == 204
    assert response.content == b""

    assert client.get(f"/products/{created['id']}").status_code == 404


def test_delete_unknown_product_returns_404(client):
    response = client.delete("/products/999")
    assert response.status_code == 404


# --- Ids ---------------------------------------------------------------------


def test_ids_are_incremented(client):
    first = create_product(client, "Keyboard")
    second = create_product(client, "Mouse")
    assert (first["id"], second["id"]) == (1, 2)


def test_deleted_id_is_not_reused(client):
    first = create_product(client, "Keyboard")
    client.delete(f"/products/{first['id']}")

    second = create_product(client, "Mouse")
    assert second["id"] == 2


# --- Withdraw ----------------------------------------------------------------


@pytest.mark.parametrize("quantity, remaining", [(3, 7), (10, 0)])
def test_withdraw_updates_product(client, quantity, remaining):
    other = create_product(client, "Mouse")
    product = create_product(client, quantity=10)
    url = f"/products/{product['id']}"

    response = client.post(f"{url}/withdraw", json={"quantity": quantity})

    expected = {**product, "quantity": remaining}
    assert response.status_code == 200
    assert response.json() == expected
    read = client.get(url)
    assert read.status_code == 200
    assert read.json() == expected
    assert client.get(f"/products/{other['id']}").json() == other


def test_withdraw_insufficient_stock_returns_409(client):
    product = create_product(client, quantity=10)
    url = f"/products/{product['id']}"

    response = client.post(f"{url}/withdraw", json={"quantity": 11})

    assert response.status_code == 409
    assert client.get(url).json() == product


def test_withdraw_unknown_product_returns_404(client):
    response = client.post("/products/999/withdraw", json={"quantity": 1})
    assert response.status_code == 404
    assert response.json() == {"detail": "Product 999 not found"}


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"quantity": None},
        {"quantity": 0},
        {"quantity": -1},
        {"quantity": 1.5},
        {"quantity": 3.0},
        {"quantity": "3"},
        {"quantity": True},
        {"quantity": []},
        {"quantity": {}},
    ],
)
def test_withdraw_rejects_invalid_quantity(client, payload):
    product = create_product(client)
    url = f"/products/{product['id']}"

    response = client.post(f"{url}/withdraw", json=payload)

    assert response.status_code == 422
    assert client.get(url).json() == product
