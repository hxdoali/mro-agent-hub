"""Ingest MRO product catalog into FAISS vector store."""

import json
import os
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from mro_agent_hub.config import settings


def load_products(path: str | None = None) -> list[dict]:
    path = path or settings.products_path
    with open(path) as f:
        return json.load(f)


def product_to_text(p: dict) -> str:
    """Create a rich text representation for embedding."""
    specs = ", ".join(f"{k}: {v}" for k, v in (p.get("specs") or {}).items())
    tags = ", ".join(p.get("tags", []))
    return (
        f"{p['name']} — {p['category']} / {p.get('subcategory', '')}\n"
        f"Brand: {p.get('brand', 'N/A')} | SKU: {p['sku']} | Price: ${p.get('price', 'N/A')}\n"
        f"{p['description']}\n"
        f"Specs: {specs}\n"
        f"Tags: {tags}"
    )


def build_index(products: list[dict], model_name: str | None = None) -> tuple[faiss.IndexFlatIP, np.ndarray]:
    model = SentenceTransformer(model_name or settings.embedding_model)
    texts = [product_to_text(p) for p in products]
    embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=True)
    embeddings = np.array(embeddings, dtype="float32")

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)
    return index, embeddings


def save_index(index: faiss.IndexFlatIP, path: str | None = None):
    path = path or settings.faiss_index_path
    os.makedirs(path, exist_ok=True)
    faiss.write_index(index, os.path.join(path, "products.index"))


def main():
    print("Loading products...")
    products = load_products()
    print(f"Loaded {len(products)} products")

    print("Building FAISS index...")
    index, _ = build_index(products)
    print(f"Index built: {index.ntotal} vectors, dim={index.d}")

    save_index(index)
    print(f"Index saved to {settings.faiss_index_path}")


if __name__ == "__main__":
    main()
