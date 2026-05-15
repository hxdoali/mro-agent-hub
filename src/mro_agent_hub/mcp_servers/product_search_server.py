"""MCP tool server for MRO product search (RAG-powered)."""

import json

from mcp.server.fastmcp import FastMCP

from mro_agent_hub.rag.retriever import retriever

mcp = FastMCP("product-search", host="0.0.0.0", port=8001)


@mcp.tool()
def search_products(query: str, top_k: int = 5) -> str:
    """Search the MRO product catalog by description, use case, or specification.
    
    Args:
        query: Natural language search query (e.g. "safety glasses for chemical splash protection")
        top_k: Number of results to return (default 5)
    
    Returns:
        JSON array of matching products with relevance scores.
    """
    results = retriever.search(query, top_k=top_k)
    return json.dumps(results, indent=2)


@mcp.tool()
def get_product_details(sku: str) -> str:
    """Get full details for a specific product by SKU.
    
    Args:
        sku: Product SKU (e.g. "MRO-00042")
    
    Returns:
        JSON object with product details, or error message if not found.
    """
    product = retriever.get_by_sku(sku)
    if product is None:
        return json.dumps({"error": f"Product {sku} not found"})
    return json.dumps(product, indent=2)


@mcp.tool()
def compare_products(skus: list[str]) -> str:
    """Compare multiple products side by side.
    
    Args:
        skus: List of SKUs to compare (e.g. ["MRO-00001", "MRO-00002"])
    
    Returns:
        JSON array of product details for comparison.
    """
    products = []
    for sku in skus:
        p = retriever.get_by_sku(sku)
        if p:
            products.append(p)
    if not products:
        return json.dumps({"error": "No matching products found"})
    return json.dumps(products, indent=2)


@mcp.tool()
def browse_category(category: str, limit: int = 10) -> str:
    """Browse products in a specific category.
    
    Args:
        category: Category name (e.g. "Safety & PPE", "Power Tools", "HVAC", "Plumbing", "Electrical", "Fasteners & Hardware")
        limit: Max number of products to return
    
    Returns:
        JSON array of products in that category.
    """
    products = retriever.get_by_category(category, limit=limit)
    summary = [
        {"sku": p["sku"], "name": p["name"], "price": p.get("price"), "brand": p.get("brand")}
        for p in products
    ]
    return json.dumps(summary, indent=2)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
