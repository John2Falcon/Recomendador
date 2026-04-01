"""
Recommendation engine — filtrado colaborativo user-based e item-based.
"""

from __future__ import annotations
import math
from collections import defaultdict
from typing import Optional


# ---------------------------------------------------------------------------
# Tipos simples
# ---------------------------------------------------------------------------

# user_id → {item_id: rating}
InteractionMatrix = dict[str, dict[str, float]]


# ---------------------------------------------------------------------------
# Similitud coseno
# ---------------------------------------------------------------------------

def cosine_similarity(vec_a: dict[str, float], vec_b: dict[str, float]) -> float:
    """Similitud coseno entre dos vectores dispersos (representados como dicts)."""
    if not vec_a or not vec_b:
        return 0.0

    # Solo los ítems en común contribuyen al producto punto
    common = set(vec_a) & set(vec_b)
    dot = sum(vec_a[k] * vec_b[k] for k in common)

    norm_a = math.sqrt(sum(v ** 2 for v in vec_a.values()))
    norm_b = math.sqrt(sum(v ** 2 for v in vec_b.values()))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot / (norm_a * norm_b)


# ---------------------------------------------------------------------------
# Recomendador user-based
# ---------------------------------------------------------------------------

class UserBasedRecommender:
    """
    Filtrado colaborativo user-based.

    Flujo:
        1. Calcula similitud coseno entre el usuario objetivo y todos los demás.
        2. Selecciona los k vecinos más cercanos.
        3. Agrega sus ratings (ponderados por similitud) sobre ítems no vistos.
        4. Devuelve el top-n items con mayor score.
    """

    def __init__(self, k_neighbors: int = 5, min_similarity: float = 0.0):
        self.k = k_neighbors
        self.min_similarity = min_similarity
        self._matrix: InteractionMatrix = {}

    # ------------------------------------------------------------------
    # Carga de datos
    # ------------------------------------------------------------------

    def fit(self, matrix: InteractionMatrix) -> "UserBasedRecommender":
        """Carga la matriz de interacciones (no entrena nada, es memoria)."""
        self._matrix = matrix
        return self

    def add_interaction(self, user_id: str, item_id: str, rating: float = 1.0) -> None:
        """Agrega o actualiza una interacción individual."""
        self._matrix.setdefault(user_id, {})[item_id] = rating

    # ------------------------------------------------------------------
    # Vecinos
    # ------------------------------------------------------------------

    def get_neighbors(self, user_id: str) -> list[tuple[str, float]]:
        """Retorna lista de (user_id, similitud) ordenada de mayor a menor."""
        if user_id not in self._matrix:
            return []

        target_vec = self._matrix[user_id]
        similarities: list[tuple[str, float]] = []

        for other_id, other_vec in self._matrix.items():
            if other_id == user_id:
                continue
            sim = cosine_similarity(target_vec, other_vec)
            if sim >= self.min_similarity:
                similarities.append((other_id, sim))

        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[: self.k]

    # ------------------------------------------------------------------
    # Recomendaciones
    # ------------------------------------------------------------------

    def recommend(self, user_id: str, n: int = 5) -> list[dict]:
        """
        Genera recomendaciones para un usuario.

        Returns:
            Lista de dicts con {item_id, score, explanation}.
        """
        if user_id not in self._matrix:
            # Cold-start: devuelve los ítems más populares globalmente
            return self._popular_items(n)

        seen = set(self._matrix[user_id])
        neighbors = self.get_neighbors(user_id)

        if not neighbors:
            return self._popular_items(n, exclude=seen)

        # Acumula scores ponderados por similitud
        score_num: dict[str, float] = defaultdict(float)
        score_den: dict[str, float] = defaultdict(float)
        contributors: dict[str, list[str]] = defaultdict(list)

        for neighbor_id, sim in neighbors:
            for item_id, rating in self._matrix[neighbor_id].items():
                if item_id not in seen:
                    score_num[item_id] += sim * rating
                    score_den[item_id] += abs(sim)
                    contributors[item_id].append(neighbor_id)

        results = []
        for item_id, num in score_num.items():
            den = score_den[item_id]
            score = num / den if den > 0 else 0.0
            results.append(
                {
                    "item_id": item_id,
                    "score": round(score, 4),
                    "explanation": f"Recomendado por {', '.join(contributors[item_id][:3])}",
                }
            )

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:n]

    # ------------------------------------------------------------------
    # Popular (fallback cold-start)
    # ------------------------------------------------------------------

    def _popular_items(self, n: int, exclude: Optional[set] = None) -> list[dict]:
        """Items ordenados por número de interacciones (fallback)."""
        exclude = exclude or set()
        counts: dict[str, float] = defaultdict(float)

        for user_vec in self._matrix.values():
            for item_id, rating in user_vec.items():
                if item_id not in exclude:
                    counts[item_id] += rating

        total = sum(counts.values()) or 1
        results = [
            {
                "item_id": item_id,
                "score": round(count / total, 4),
                "explanation": "Popular entre todos los usuarios",
            }
            for item_id, count in sorted(counts.items(), key=lambda x: x[1], reverse=True)
        ]
        return results[:n]


# ---------------------------------------------------------------------------
# Recomendador item-based (para "usuarios que vieron esto también vieron…")
# ---------------------------------------------------------------------------

class ItemBasedRecommender:
    """
    Filtrado colaborativo item-based.

    Calcula la similitud entre ítems mirando qué usuarios los compartieron.
    Más eficiente para serving en producción porque la tabla de similitudes
    se puede precalcular offline.
    """

    def __init__(self, min_similarity: float = 0.05):
        self.min_similarity = min_similarity
        self._item_vectors: dict[str, dict[str, float]] = {}  # item → {user: rating}
        self._similarity_cache: dict[tuple[str, str], float] = {}

    def fit(self, matrix: InteractionMatrix) -> "ItemBasedRecommender":
        """Construye los vectores ítem → usuarios e invalida el caché."""
        self._item_vectors = defaultdict(dict)
        for user_id, items in matrix.items():
            for item_id, rating in items.items():
                self._item_vectors[item_id][user_id] = rating
        self._similarity_cache.clear()
        return self

    def item_similarity(self, item_a: str, item_b: str) -> float:
        key = tuple(sorted([item_a, item_b]))
        if key not in self._similarity_cache:
            sim = cosine_similarity(
                self._item_vectors.get(item_a, {}),
                self._item_vectors.get(item_b, {}),
            )
            self._similarity_cache[key] = sim
        return self._similarity_cache[key]

    def similar_items(self, item_id: str, n: int = 5) -> list[dict]:
        """Ítems más parecidos a item_id."""
        if item_id not in self._item_vectors:
            return []

        results = []
        for other_id in self._item_vectors:
            if other_id == item_id:
                continue
            sim = self.item_similarity(item_id, other_id)
            if sim >= self.min_similarity:
                results.append({"item_id": other_id, "similarity": round(sim, 4)})

        results.sort(key=lambda x: x["similarity"], reverse=True)
        return results[:n]
