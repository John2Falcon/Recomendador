"""
Modelos Pydantic para validación de requests y responses.
"""

from pydantic import BaseModel, Field
from typing import Optional


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------

class InteractionCreate(BaseModel):
    user_id: str = Field(..., example="user_42")
    item_id: str = Field(..., example="movie_dune")
    rating: float = Field(default=1.0, ge=0.0, le=5.0, example=4.5)

    model_config = {"json_schema_extra": {
        "example": {"user_id": "user_42", "item_id": "movie_dune", "rating": 4.5}
    }}


class SimilarItemsRequest(BaseModel):
    item_id: str = Field(..., example="movie_dune")
    n: int = Field(default=5, ge=1, le=50)


# ---------------------------------------------------------------------------
# Responses
# ---------------------------------------------------------------------------

class RecommendationItem(BaseModel):
    item_id: str
    score: float
    explanation: str


class RecommendationResponse(BaseModel):
    user_id: str
    recommendations: list[RecommendationItem]
    total: int
    strategy: str  # "collaborative" | "popular" (cold-start)


class SimilarItem(BaseModel):
    item_id: str
    similarity: float


class SimilarItemsResponse(BaseModel):
    item_id: str
    similar_items: list[SimilarItem]
    total: int


class NeighborItem(BaseModel):
    user_id: str
    similarity: float


class NeighborsResponse(BaseModel):
    user_id: str
    neighbors: list[NeighborItem]


class InteractionResponse(BaseModel):
    status: str
    user_id: str
    item_id: str
    rating: float


class MatrixResponse(BaseModel):
    users: list[str]
    items: list[str]
    matrix: dict[str, dict[str, float]]
    total_interactions: int


class HealthResponse(BaseModel):
    status: str
    users: int
    items: int
    interactions: int
