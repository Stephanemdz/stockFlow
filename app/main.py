"""StockFlow application: configuration and API routes."""

import os

from fastapi import FastAPI, HTTPException, Response, status

from app.models import HealthResponse, Product, ProductCreate, VersionResponse, WithdrawRequest
from app.store import store

# Configuration read from environment variables, with default values.
APP_NAME = os.getenv("APP_NAME", "StockFlow")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description="Simple stock management API (in-memory storage).",
)


def _not_found(product_id: int) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Product {product_id} not found",
    )


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health():
    return {"status": "ok"}


@app.get("/version", response_model=VersionResponse, tags=["system"])
def version():
    return {"name": APP_NAME, "version": APP_VERSION}


@app.get("/products", response_model=list[Product], tags=["products"])
def list_products():
    return store.list_all()


@app.get("/products/{product_id}", response_model=Product, tags=["products"])
def get_product(product_id: int):
    product = store.get(product_id)
    if product is None:
        raise _not_found(product_id)
    return product


@app.post(
    "/products",
    response_model=Product,
    status_code=status.HTTP_201_CREATED,
    tags=["products"],
)
def create_product(payload: ProductCreate):
    return store.create(payload.name, payload.quantity)


@app.delete(
    "/products/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["products"],
)

def delete_product(product_id: int):
    if not store.delete(product_id):
        raise _not_found(product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/products/{product_id}/withdraw", response_model=Product, tags=["products"])
def withdraw_product(product_id: int, payload: WithdrawRequest):
    product = store.get(product_id)
    if product is None:
        raise _not_found(product_id)

    if payload.quantity > product.quantity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Insufficient stock",
        )

    product.quantity -= payload.quantity
    return product
