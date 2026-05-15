"""MCP tool server for order management and recommendations."""

import json
import random
from datetime import datetime, timedelta

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("order-tools", host="0.0.0.0", port=8003)

# Simulated order history (in production this would query Aurora/PostgreSQL)
_DEMO_CUSTOMERS = {
    "CUST-001": {"name": "Midwest Manufacturing Co.", "industry": "Manufacturing"},
    "CUST-002": {"name": "Pacific HVAC Services", "industry": "HVAC"},
    "CUST-003": {"name": "Great Lakes Electrical", "industry": "Electrical"},
    "CUST-004": {"name": "Summit Construction Group", "industry": "Construction"},
}

def _generate_order_history(customer_id: str) -> list[dict]:
    """Generate realistic demo order history."""
    random.seed(hash(customer_id))
    categories = {
        "CUST-001": ["Safety & PPE", "Power Tools", "Fasteners & Hardware"],
        "CUST-002": ["HVAC", "Safety & PPE", "Electrical"],
        "CUST-003": ["Electrical", "Safety & PPE", "Power Tools"],
        "CUST-004": ["Safety & PPE", "Power Tools", "Plumbing", "Fasteners & Hardware"],
    }
    
    customer_cats = categories.get(customer_id, ["Safety & PPE"])
    orders = []
    base_date = datetime.now()
    
    for i in range(random.randint(5, 12)):
        order_date = base_date - timedelta(days=random.randint(1, 365))
        orders.append({
            "order_id": f"ORD-{random.randint(10000, 99999)}",
            "date": order_date.strftime("%Y-%m-%d"),
            "items": [
                {
                    "sku": f"MRO-{random.randint(1, 200):05d}",
                    "quantity": random.randint(1, 50),
                    "category": random.choice(customer_cats),
                }
                for _ in range(random.randint(1, 5))
            ],
            "total": round(random.uniform(50, 5000), 2),
            "status": random.choice(["delivered", "delivered", "delivered", "in_transit", "processing"]),
        })
    
    return sorted(orders, key=lambda x: x["date"], reverse=True)


@mcp.tool()
def get_order_history(customer_id: str, limit: int = 10) -> str:
    """Retrieve recent order history for a customer.
    
    Args:
        customer_id: Customer ID (e.g. "CUST-001")
        limit: Max number of orders to return
    
    Returns:
        JSON with customer info and recent orders.
    """
    customer = _DEMO_CUSTOMERS.get(customer_id)
    if customer is None:
        return json.dumps({"error": f"Customer {customer_id} not found"})
    
    orders = _generate_order_history(customer_id)[:limit]
    return json.dumps({
        "customer": customer,
        "customer_id": customer_id,
        "orders": orders,
    }, indent=2)


@mcp.tool()
def suggest_reorder(customer_id: str) -> str:
    """Suggest products for reorder based on purchase patterns.
    
    Args:
        customer_id: Customer ID
    
    Returns:
        JSON with reorder suggestions based on order frequency and timing.
    """
    customer = _DEMO_CUSTOMERS.get(customer_id)
    if customer is None:
        return json.dumps({"error": f"Customer {customer_id} not found"})
    
    orders = _generate_order_history(customer_id)
    
    sku_counts: dict[str, int] = {}
    for order in orders:
        for item in order["items"]:
            sku_counts[item["sku"]] = sku_counts.get(item["sku"], 0) + item["quantity"]
    
    top_skus = sorted(sku_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    
    suggestions = [
        {
            "sku": sku,
            "total_ordered": count,
            "reason": f"Ordered {count} units across {len(orders)} orders — likely a recurring need",
            "suggested_quantity": max(1, count // max(1, len(orders))),
        }
        for sku, count in top_skus
    ]
    
    return json.dumps({
        "customer_id": customer_id,
        "customer": customer["name"],
        "suggestions": suggestions,
    }, indent=2)


@mcp.tool()
def check_availability(sku: str) -> str:
    """Check real-time stock availability for a product.
    
    Args:
        sku: Product SKU
    
    Returns:
        JSON with availability status, estimated delivery, and warehouse info.
    """
    random.seed(hash(sku))
    in_stock = random.random() > 0.15  # 85% in stock
    qty = random.randint(10, 500) if in_stock else 0
    
    return json.dumps({
        "sku": sku,
        "in_stock": in_stock,
        "quantity_available": qty,
        "warehouse": random.choice(["Chicago, IL", "Dallas, TX", "Atlanta, GA", "Portland, OR"]),
        "estimated_delivery": "1-2 business days" if in_stock else "5-7 business days (backorder)",
    }, indent=2)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
