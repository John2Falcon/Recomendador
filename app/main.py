"""
API de recomendaciones — FastAPI
================================

Endpoints:
    POST   /interactions          — registrar una interacción usuario-ítem
    GET    /recommendations/{uid} — recomendaciones personalizadas
    GET    /similar/{item_id}     — ítems similares (item-based)
    GET    /neighbors/{uid}       — vecinos más cercanos de un usuario
    GET    /matrix                — ver la matriz completa (debug)
    GET    /health                — estado del servidor
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.recommender import UserBasedRecommender, ItemBasedRecommender
from app.models import (
    InteractionCreate,
    InteractionResponse,
    RecommendationResponse,
    RecommendationItem,
    SimilarItemsResponse,
    SimilarItem,
    NeighborsResponse,
    NeighborItem,
    MatrixResponse,
    HealthResponse,
)
from app.data import SEED_MATRIX, ITEM_CATALOG

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Recommendation API",
    description="Sistema de recomendación con filtrado colaborativo user-based e item-based.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Estado global (en producción: Redis / base de datos)
# ---------------------------------------------------------------------------

interaction_matrix: dict[str, dict[str, float]] = {
    user: dict(items) for user, items in SEED_MATRIX.items()
}

user_rec  = UserBasedRecommender(k_neighbors=3, min_similarity=0.0).fit(interaction_matrix)
item_rec  = ItemBasedRecommender(min_similarity=0.0).fit(interaction_matrix)


def _rebuild_recommenders() -> None:
    """Reconstruye ambos recomendadores tras una nueva interacción."""
    user_rec.fit(interaction_matrix)
    item_rec.fit(interaction_matrix)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _count_interactions() -> int:
    return sum(len(v) for v in interaction_matrix.values())


# ---------------------------------------------------------------------------
# Rutas
# ---------------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse, tags=["Sistema"])
def health():
    """Devuelve estadísticas básicas del estado del sistema."""
    all_items = {item for items in interaction_matrix.values() for item in items}
    return HealthResponse(
        status="ok",
        users=len(interaction_matrix),
        items=len(all_items),
        interactions=_count_interactions(),
    )


@app.post("/interactions", response_model=InteractionResponse, tags=["Datos"])
def add_interaction(body: InteractionCreate):
    """
    Registra una interacción usuario-ítem (vista, rating, compra…).

    - Si el usuario no existe, lo crea.
    - Recalcula los recomendadores automáticamente.
    """
    interaction_matrix.setdefault(body.user_id, {})[body.item_id] = body.rating
    _rebuild_recommenders()

    return InteractionResponse(
        status="created",
        user_id=body.user_id,
        item_id=body.item_id,
        rating=body.rating,
    )


@app.get(
    "/recommendations/{user_id}",
    response_model=RecommendationResponse,
    tags=["Recomendaciones"],
)
def get_recommendations(
    user_id: str,
    n: int = Query(default=5, ge=1, le=20, description="Número de recomendaciones"),
):
    """
    Devuelve recomendaciones personalizadas para un usuario.

    - **Usuario conocido**: filtrado colaborativo user-based.
    - **Usuario nuevo (cold-start)**: devuelve los ítems más populares.
    """
    recs = user_rec.recommend(user_id, n=n)

    # Detecta si hubo cold-start (todas las explicaciones son "Popular…")
    is_cold = all("Popular" in r["explanation"] for r in recs)

    return RecommendationResponse(
        user_id=user_id,
        recommendations=[RecommendationItem(**r) for r in recs],
        total=len(recs),
        strategy="popular" if is_cold else "collaborative",
    )


@app.get(
    "/similar/{item_id}",
    response_model=SimilarItemsResponse,
    tags=["Recomendaciones"],
)
def get_similar_items(
    item_id: str,
    n: int = Query(default=5, ge=1, le=20, description="Número de ítems similares"),
):
    """
    Devuelve los N ítems más similares a un ítem dado (item-based CF).

    Útil para el widget "Usuarios que vieron esto también vieron…"
    """
    similar = item_rec.similar_items(item_id, n=n)

    if not similar and item_id not in {
        i for items in interaction_matrix.values() for i in items
    }:
        raise HTTPException(status_code=404, detail=f"Ítem '{item_id}' no encontrado")

    return SimilarItemsResponse(
        item_id=item_id,
        similar_items=[SimilarItem(**s) for s in similar],
        total=len(similar),
    )


@app.get(
    "/neighbors/{user_id}",
    response_model=NeighborsResponse,
    tags=["Recomendaciones"],
)
def get_neighbors(
    user_id: str,
    k: int = Query(default=5, ge=1, le=20, description="Número de vecinos"),
):
    """
    Devuelve los K vecinos más similares al usuario (útil para debugging y explicabilidad).
    """
    if user_id not in interaction_matrix:
        raise HTTPException(status_code=404, detail=f"Usuario '{user_id}' no encontrado")

    user_rec_k = UserBasedRecommender(k_neighbors=k).fit(interaction_matrix)
    neighbors = user_rec_k.get_neighbors(user_id)

    return NeighborsResponse(
        user_id=user_id,
        neighbors=[NeighborItem(user_id=uid, similarity=sim) for uid, sim in neighbors],
    )


@app.get("/matrix", response_model=MatrixResponse, tags=["Debug"])
def get_matrix():
    """
    Devuelve la matriz completa de interacciones.

    ⚠️  Solo para desarrollo — en producción protege este endpoint.
    """
    all_items = sorted({i for items in interaction_matrix.values() for i in items})
    return MatrixResponse(
        users=sorted(interaction_matrix.keys()),
        items=all_items,
        matrix=interaction_matrix,
        total_interactions=_count_interactions(),
    )


@app.get("/catalog", tags=["Datos"])
def get_catalog():
    """Devuelve el catálogo de ítems disponibles."""
    return {"catalog": ITEM_CATALOG, "total": len(ITEM_CATALOG)}
