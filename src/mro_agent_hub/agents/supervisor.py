"""LangGraph supervisor agent that routes to specialist agents via MCP tools."""

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import create_react_agent

from mro_agent_hub.agents.llm import get_llm
from mro_agent_hub.agents.state import AgentState
from mro_agent_hub.config import settings

SUPERVISOR_SYSTEM = """You are the MRO Digital Assistant supervisor for a maintenance, repair, and operations supply company.
Your job is to understand the customer's request and route it to the right specialist agent.

You have three specialist agents:
1. **product_search** — For finding products, comparing items, browsing categories, and answering product questions. Route here for: product recommendations, "show me", "find me", "what do you have", specifications, comparisons.
2. **knowledge** — For safety data sheets, compliance requirements, PPE guidelines, and technical documentation. Route here for: "is it safe", "what PPE", safety sheets, SDS, hazard info, compliance.
3. **order** — For order history, reorder suggestions, stock availability, and account questions. Route here for: "my orders", "reorder", "in stock", availability, past purchases.

Based on the user's message, decide which agent to route to.
If the query is general (greeting, unclear) respond directly without routing.
Always be helpful, professional, and knowledgeable about MRO supplies."""

PRODUCT_AGENT_SYSTEM = """You are a product search specialist for an MRO supply company.
Use your tools to find products, look up details, compare items, and browse categories.
Always provide specific product recommendations with SKUs, prices, and key specs.
If the search returns no results, suggest alternative search terms."""

KNOWLEDGE_AGENT_SYSTEM = """You are a safety and compliance specialist for an MRO supply company.
Use your tools to retrieve safety data sheets, search compliance documentation, and provide PPE requirements.
Always prioritize safety. When in doubt, recommend more protective measures.
Cite specific SDS document IDs when referencing safety information."""

ORDER_AGENT_SYSTEM = """You are an order management specialist for an MRO supply company.
Use your tools to look up order history, suggest reorders based on purchase patterns, and check stock availability.
Be proactive about suggesting reorders for frequently purchased items.
Always confirm customer ID before looking up account information."""


async def build_graph() -> StateGraph:
    """Build the multi-agent supervisor graph with MCP tool connections."""
    llm = get_llm()

    mcp_client = MultiServerMCPClient(
        {
            "product-search": {
                "url": settings.mcp_product_url,
                "transport": "streamable_http",
            },
            "knowledge-base": {
                "url": settings.mcp_knowledge_url,
                "transport": "streamable_http",
            },
            "order-tools": {
                "url": settings.mcp_order_url,
                "transport": "streamable_http",
            },
        }
    )

    all_tools = await mcp_client.get_tools()

    product_tools = [t for t in all_tools if t.name in ("search_products", "get_product_details", "compare_products", "browse_category")]
    knowledge_tools = [t for t in all_tools if t.name in ("get_safety_sheet", "search_safety_docs", "get_ppe_requirements")]
    order_tools = [t for t in all_tools if t.name in ("get_order_history", "suggest_reorder", "check_availability")]

    product_agent = create_react_agent(llm, product_tools, prompt=PRODUCT_AGENT_SYSTEM)
    knowledge_agent = create_react_agent(llm, knowledge_tools, prompt=KNOWLEDGE_AGENT_SYSTEM)
    order_agent = create_react_agent(llm, order_tools, prompt=ORDER_AGENT_SYSTEM)

    def supervisor_route(state: AgentState) -> str:
        """Use LLM to classify intent and pick the next agent."""
        messages = state["messages"]
        route_prompt = (
            "Based on the user's message, respond with ONLY one of these exact words:\n"
            "- product_search (for product queries)\n"
            "- knowledge (for safety/compliance queries)\n"
            "- order (for order/reorder/availability queries)\n"
            "- direct (for general conversation)\n\n"
            f"User message: {messages[-1].content}"
        )
        response = llm.invoke([
            SystemMessage(content=SUPERVISOR_SYSTEM),
            HumanMessage(content=route_prompt),
        ])
        route = response.content.strip().lower()

        valid_routes = {"product_search", "knowledge", "order", "direct"}
        for r in valid_routes:
            if r in route:
                return r
        return "direct"

    async def _invoke_with_retry(agent, messages, retries=2):
        for attempt in range(retries + 1):
            try:
                result = await agent.ainvoke({"messages": messages})
                return result
            except Exception as e:
                if attempt < retries and "tool_use_failed" in str(e):
                    continue
                raise

    async def product_node(state: AgentState) -> dict:
        result = await _invoke_with_retry(product_agent, state["messages"])
        return {"messages": result["messages"][-1:]}

    async def knowledge_node(state: AgentState) -> dict:
        result = await _invoke_with_retry(knowledge_agent, state["messages"])
        return {"messages": result["messages"][-1:]}

    async def order_node(state: AgentState) -> dict:
        result = await _invoke_with_retry(order_agent, state["messages"])
        return {"messages": result["messages"][-1:]}

    async def direct_node(state: AgentState) -> dict:
        response = await llm.ainvoke([
            SystemMessage(content=SUPERVISOR_SYSTEM),
            *state["messages"],
        ])
        return {"messages": [response]}

    graph = StateGraph(AgentState)
    graph.add_node("product_search", product_node)
    graph.add_node("knowledge", knowledge_node)
    graph.add_node("order", order_node)
    graph.add_node("direct", direct_node)

    graph.set_conditional_entry_point(
        supervisor_route,
        {
            "product_search": "product_search",
            "knowledge": "knowledge",
            "order": "order",
            "direct": "direct",
        },
    )

    graph.add_edge("product_search", END)
    graph.add_edge("knowledge", END)
    graph.add_edge("order", END)
    graph.add_edge("direct", END)

    return graph.compile()
