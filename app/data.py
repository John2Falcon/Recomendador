"""
Datos de ejemplo para arrancar el servidor con contenido demostrable.
Simula un catálogo de películas con ratings de varios usuarios.
"""

SEED_MATRIX: dict[str, dict[str, float]] = {
    "ana": {
        "dune":          5.0,
        "oppenheimer":   4.0,
        "poor_things":   4.5,
    },
    "bruno": {
        "dune":          4.0,
        "barbie":        5.0,
        "past_lives":    4.5,
    },
    "carla": {
        "dune":          5.0,
        "oppenheimer":   4.5,
        "barbie":        3.5,
        "the_zone":      4.0,
    },
    "diego": {
        "oppenheimer":   5.0,
        "poor_things":   4.0,
        "past_lives":    3.5,
    },
    "elena": {
        "dune":          4.5,
        "barbie":        4.0,
        "the_zone":      5.0,
    },
}

ITEM_CATALOG: dict[str, dict] = {
    "dune":          {"title": "Dune: Part Two",     "genre": "Sci-Fi",  "year": 2024},
    "oppenheimer":   {"title": "Oppenheimer",         "genre": "Drama",   "year": 2023},
    "barbie":        {"title": "Barbie",              "genre": "Comedy",  "year": 2023},
    "poor_things":   {"title": "Poor Things",         "genre": "Drama",   "year": 2023},
    "past_lives":    {"title": "Past Lives",          "genre": "Romance", "year": 2023},
    "the_zone":      {"title": "The Zone of Interest","genre": "Drama",   "year": 2023},
}
