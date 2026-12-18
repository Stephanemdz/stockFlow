"""Pydantic models: shape of the data received (requests) and returned (responses)."""

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, StrictInt

# A name is stripped of leading and trailing whitespace, then must contain
# between 1 and 100 characters. Otherwise FastAPI automatically returns a 422.
Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
]

# A quantity is an integer greater than or equal to 0. Strict mode rejects
# values that are not real integers, such as "10", 10.0 or true.
Quantity = Annotated[int, Field(strict=True, ge=0)]


class ProductCreate(BaseModel):
    """Request body for POST /products."""

    name: Name
    quantity: Quantity


class Product(BaseModel):
    """A product as returned by the API."""

    id: int
    name: str
    quantity: int


class HealthResponse(BaseModel):
    status: str


class VersionResponse(BaseModel):
    name: str
    version: str

class WithdrawRequest(BaseModel):
    quantity: StrictInt = Field(..., gt=0)
