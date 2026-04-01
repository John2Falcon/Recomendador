"""
Tests de integración para la API de recomendaciones.
Ejecutar con: pytest tests/test_api.py -v
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["users"] > 0
    assert data["interactions"] > 0


# ---------------------------------------------------------------------------
# Interactions
# ---------------------------------------------------------------------------

def test_add_interaction():
    r = client.post("/interactions", json={
        "user_id": "test_user",
        "item_id": "dune",
        "rating": 5.0,
    })
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "created"
    assert data["user_id"] == "test_user"
    assert data["rating"] == 5.0


def test_add_interaction_invalid_rating():
    r = client.post("/interactions", json={
        "user_id": "test_user",
        "item_id": "dune",
        "rating": 99.0,   # fuera de rango [0, 5]
    })
    assert r.status_code == 422


# ---------------------------------------------------------------------------
# Recommendations
# ---------------------------------------------------------------------------

def test_recommendations_known_user():
    r = client.get("/recommendations/ana?n=3")
    assert r.status_code == 200
    data = r.json()
    assert data["user_id"] == "ana"
    assert len(data["recommendations"]) <= 3
    assert data["strategy"] in ("collaborative", "popular")


def test_recommendations_cold_start():
    """Usuario nuevo debe recibir ítems populares."""
    r = client.get("/recommendations/usuario_nuevo_xyz?n=5")
    assert r.status_code == 200
    data = r.json()
    assert data["strategy"] == "popular"
    assert len(data["recommendations"]) > 0


def test_recommendations_n_limit():
    r = client.get("/recommendations/ana?n=2")
    data = r.json()
    assert len(data["recommendations"]) <= 2


# ---------------------------------------------------------------------------
# Similar items
# ---------------------------------------------------------------------------

def test_similar_items_known():
    r = client.get("/similar/dune?n=3")
    assert r.status_code == 200
    data = r.json()
    assert data["item_id"] == "dune"
    assert len(data["similar_items"]) <= 3
    for item in data["similar_items"]:
        assert 0.0 <= item["similarity"] <= 1.0


def test_similar_items_not_found():
    r = client.get("/similar/item_que_no_existe")
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# Neighbors
# ---------------------------------------------------------------------------

def test_neighbors_known_user():
    r = client.get("/neighbors/ana?k=3")
    assert r.status_code == 200
    data = r.json()
    assert data["user_id"] == "ana"
    assert len(data["neighbors"]) <= 3
    for n in data["neighbors"]:
        assert 0.0 <= n["similarity"] <= 1.0


def test_neighbors_unknown_user():
    r = client.get("/neighbors/usuario_fantasma")
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# Matrix + Catalog
# ---------------------------------------------------------------------------

def test_matrix():
    r = client.get("/matrix")
    assert r.status_code == 200
    data = r.json()
    assert "users" in data
    assert "matrix" in data
    assert data["total_interactions"] > 0


def test_catalog():
    r = client.get("/catalog")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] > 0
