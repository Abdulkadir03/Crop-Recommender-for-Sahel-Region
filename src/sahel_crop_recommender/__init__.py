from functools import lru_cache

from .data import load_recommender
from .recommend import Recommender

__all__ = ["Recommender", "load_recommender", "recommend"]


@lru_cache(maxsize=1)
def _default() -> Recommender:
    return load_recommender()


def recommend(*args, **kwargs) -> dict:
    """Module-level convenience: loads the default artefacts once, then calls Recommender.recommend."""
    return _default().recommend(*args, **kwargs)
