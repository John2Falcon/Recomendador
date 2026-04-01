# 🎬 Recommendation API

Sistema de recomendación con **filtrado colaborativo** user-based e item-based, construido con FastAPI y Python puro (sin dependencias de ML externas).

> "Usuarios que vieron esto también vieron…"

---

## ¿Qué hace?

- Registra interacciones usuario-ítem (vistas, ratings, compras).
- Genera recomendaciones personalizadas usando **similitud coseno** entre usuarios.
- Detecta ítems similares con filtrado **item-based**.
- Maneja **cold-start**: usuarios nuevos reciben los ítems más populares.
- Explica cada recomendación ("Recomendado por Ana, Carla").

---

## Arquitectura

```
app/
├── main.py          ← FastAPI: rutas, middleware, estado
├── recommender.py   ← Lógica pura: UserBasedRecommender, ItemBasedRecommender
├── models.py        ← Schemas Pydantic (request / response)
└── data.py          ← Datos de ejemplo (seed)
tests/
└── test_api.py      ← Tests de integración con TestClient
```

La lógica de recomendación **no depende de FastAPI** — `recommender.py` es Python puro y se puede usar de forma independiente.

---

## Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/health` | Estado del sistema |
| `POST` | `/interactions` | Registrar interacción usuario-ítem |
| `GET` | `/recommendations/{user_id}` | Recomendaciones para un usuario |
| `GET` | `/similar/{item_id}` | Ítems similares (item-based) |
| `GET` | `/neighbors/{user_id}` | Vecinos más cercanos |
| `GET` | `/matrix` | Matriz completa (debug) |
| `GET` | `/catalog` | Catálogo de ítems |

Documentación interactiva disponible en `/docs` (Swagger UI) y `/redoc`.

---

## Instalación y uso

```bash
# 1. Clonar y entrar al proyecto
git clone https://github.com/tu-usuario/recommendation-api
cd recommendation-api

# 2. Crear entorno virtual
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Levantar el servidor
uvicorn app.main:app --reload
```

La API queda disponible en `http://localhost:8000`.  
Abre `http://localhost:8000/docs` para explorarla de forma interactiva.

---

## Ejemplos de uso

### Registrar una interacción
```bash
curl -X POST http://localhost:8000/interactions \
  -H "Content-Type: application/json" \
  -d '{"user_id": "maria", "item_id": "dune", "rating": 4.5}'
```

### Obtener recomendaciones
```bash
curl http://localhost:8000/recommendations/maria?n=3
```

```json
{
  "user_id": "maria",
  "recommendations": [
    {
      "item_id": "oppenheimer",
      "score": 0.8321,
      "explanation": "Recomendado por ana, carla"
    },
    {
      "item_id": "poor_things",
      "score": 0.6142,
      "explanation": "Recomendado por ana, diego"
    }
  ],
  "total": 2,
  "strategy": "collaborative"
}
```

### Ítems similares
```bash
curl http://localhost:8000/similar/dune?n=3
```

---

## Lógica del algoritmo

### User-based (similitud coseno)

Para cada par de usuarios se calcula:

```
sim(A, B) = (A · B) / (‖A‖ × ‖B‖)
```

donde `A` y `B` son vectores dispersos de ratings.

El score de un ítem `i` para el usuario `u` se calcula como una media ponderada:

```
score(u, i) = Σ sim(u, v) × rating(v, i)
              ────────────────────────────
                      Σ |sim(u, v)|
```

### Item-based

Se transpone la matriz: en vez de usuario→ítems, se usa ítem→usuarios.  
La similitud entre dos ítems refleja qué tan seguido los mismos usuarios los valoran juntos.  
Esta tabla se puede **precalcular offline** y servir en tiempo real, lo que lo hace más escalable.

---

## Tests

```bash
pytest tests/ -v
```

---

## Posibles extensiones

- [ ] Persistencia con PostgreSQL o Redis
- [ ] Matrix Factorization (SVD con `scipy` o `implicit`)
- [ ] Autenticación con JWT
- [ ] Docker + docker-compose
- [ ] Batch job para recalcular similitudes con Celery

---

## Stack

- **Python 3.11+**
- **FastAPI** — framework web async
- **Pydantic v2** — validación de datos
- **Uvicorn** — servidor ASGI
- **pytest + httpx** — tests
