"""FAISS-based retriever for MRO product search."""

import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from mro_agent_hub.config import settings
from mro_agent_hub.rag.ingest import load_products, product_to_text


class ProductRetriever:
    """Semantic search over MRO product catalog using FAISS."""

    def __init__(self):
        self._model: SentenceTransformer | None = None
        self._index: faiss.IndexFlatIP | None = None
        self._products: list[dict] | None = None

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(settings.embedding_model)
        return self._model

    @property
    def index(self) -> faiss.IndexFlatIP:
        if self._index is None:
            index_path = Path(settings.faiss_index_path) / "products.index"
            if not index_path.exists():
                raise FileNotFoundError(
                    f"FAISS index not found at {index_path}. Run: python -m mro_agent_hub.rag.ingest"
                )
            self._index = faiss.read_index(str(index_path))
        return self._index

    @property
    def products(self) -> list[dict]:
        if self._products is None:
            self._products = load_products()
        return self._products

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        """Search products by semantic similarity. Returns top_k results with scores."""
        embedding = self.model.encode([query], normalize_embeddings=True)
        embedding = np.array(embedding, dtype="float32")

        scores, indices = self.index.search(embedding, top_k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            product = self.products[idx].copy()
            product["relevance_score"] = float(score)
            results.append(product)
        return results

    def get_by_sku(self, sku: str) -> dict | None:
        """Look up a product by SKU."""
        for p in self.products:
            if p["sku"] == sku:
                return p
        return None

    def get_by_category(self, category: str, limit: int = 20) -> list[dict]:
        """Get products in a category."""
        return [
            p for p in self.products
            if p.get("category", "").lower() == category.lower()
        ][:limit]


# Module-level singleton
retriever = ProductRetriever()
