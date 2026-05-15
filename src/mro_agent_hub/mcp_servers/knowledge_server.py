"""MCP tool server for safety documentation and compliance knowledge."""

import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("knowledge-base", host="0.0.0.0", port=8002)

SAFETY_SHEETS_DIR = Path(__file__).parent.parent.parent.parent / "data" / "safety_sheets"


def _load_safety_sheet(sds_id: str) -> str | None:
    path = SAFETY_SHEETS_DIR / f"{sds_id}.md"
    if path.exists():
        return path.read_text()
    return None


@mcp.tool()
def get_safety_sheet(sds_id: str) -> str:
    """Retrieve a Safety Data Sheet (SDS) by its ID.
    
    Args:
        sds_id: Safety Data Sheet ID (e.g. "SDS-001")
    
    Returns:
        Full SDS content in markdown, or error if not found.
    """
    content = _load_safety_sheet(sds_id)
    if content is None:
        return json.dumps({"error": f"Safety sheet {sds_id} not found"})
    return content


@mcp.tool()
def search_safety_docs(query: str) -> str:
    """Search across all safety data sheets for relevant information.
    
    Args:
        query: Search query (e.g. "chemical splash protection requirements")
    
    Returns:
        JSON array of matching SDS documents with excerpts.
    """
    query_lower = query.lower()
    results = []
    
    if not SAFETY_SHEETS_DIR.exists():
        return json.dumps({"error": "Safety sheets directory not found"})
    
    for sds_file in sorted(SAFETY_SHEETS_DIR.glob("SDS-*.md")):
        content = sds_file.read_text()
        if query_lower in content.lower():
            lines = content.split("\n")
            title = next((l for l in lines if l.startswith("# ")), sds_file.stem)
            matching_sections = []
            for i, line in enumerate(lines):
                if query_lower in line.lower():
                    start = max(0, i - 1)
                    end = min(len(lines), i + 3)
                    matching_sections.append("\n".join(lines[start:end]))
            
            results.append({
                "sds_id": sds_file.stem,
                "title": title.lstrip("# ").strip(),
                "excerpts": matching_sections[:3],
            })
    
    if not results:
        return json.dumps({"message": "No matching safety documents found", "query": query})
    return json.dumps(results, indent=2)


@mcp.tool()
def get_ppe_requirements(product_id: str) -> str:
    """Get PPE (Personal Protective Equipment) requirements for handling a product.
    
    Args:
        product_id: Product SKU or SDS ID
    
    Returns:
        PPE requirements extracted from the safety sheet.
    """
    sds_id = product_id if product_id.startswith("SDS-") else None
    
    if sds_id is None:
        return json.dumps({
            "product_id": product_id,
            "ppe_requirements": "No specific SDS found. Follow general workplace safety guidelines.",
            "general_ppe": ["Safety glasses", "Work gloves", "Steel-toe boots"]
        }, indent=2)
    
    content = _load_safety_sheet(sds_id)
    if content is None:
        return json.dumps({"error": f"Safety sheet {sds_id} not found"})
    
    ppe_section = ""
    in_ppe = False
    for line in content.split("\n"):
        if "exposure control" in line.lower() or "ppe" in line.lower() or "protective equipment" in line.lower():
            in_ppe = True
        elif line.startswith("## ") and in_ppe:
            break
        elif in_ppe:
            ppe_section += line + "\n"
    
    return json.dumps({
        "sds_id": sds_id,
        "ppe_requirements": ppe_section.strip() or "See full SDS for details.",
    }, indent=2)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
