"""LangGraph definition with nodes and conditional routing."""
from typing import Literal
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.messages import HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from datetime import datetime
import json

from langgraph_agent.state import AgentState
from langgraph_agent.prompts import (
    get_intent_prompt,
    get_answer_prompt,
    format_conversation_history
)
from tools.document_retriever import retrieve_documents, format_retrieved_chunks_for_llm
from tools.wikipedia_tool import search_wikipedia, format_wikipedia_result
from tools.stock_tool import get_stock_price, format_stock_result
from memory.message_history import get_conversation_context, add_message
from memory.session_store import get_or_create_session
from db.database import get_db
from config import settings


# Initialize LLM
llm = ChatOpenAI(
    model=settings.openai_model,
    temperature=0,
    api_key=settings.openai_api_key
)


def load_memory_node(state: AgentState) -> AgentState:
    """Load conversation history from database."""
    session_id = state["session_id"]
    
    # Get database session
    db = next(get_db())
    
    # Get or create session
    get_or_create_session(db, session_id)
    
    # Get conversation context
    messages = get_conversation_context(db, session_id, max_tokens=settings.max_tokens_per_session)
    
    # Update state
    state["messages"] = messages
    
    return state


def classify_intent_node(state: AgentState) -> AgentState:
    """Classify user query intent using LLM."""
    user_message = state["user_message"]
    
    # Check for @document prefix to force DOCUMENT_QA intent
    if user_message.strip().startswith("@document"):
        # Remove prefix and clean up
        user_message = user_message.replace("@document", "", 1).strip()
        state["user_message"] = user_message  # Update state with cleaned message
        state["intent"] = "DOCUMENT_QA"
        state["confidence"] = 1.0
        return state
    
    conversation_context = format_conversation_history(state.get("messages", []))
    
    # Get intent classification prompt
    prompt = get_intent_prompt(user_message, conversation_context)
    
    # Call LLM
    response = llm.invoke([HumanMessage(content=prompt)])
    response_text = response.content
    
    # Parse JSON response
    try:
        # Extract JSON from response (handle markdown code blocks)
        if "```json" in response_text:
            json_start = response_text.find("```json") + 7
            json_end = response_text.find("```", json_start)
            response_text = response_text[json_start:json_end].strip()
        elif "```" in response_text:
            json_start = response_text.find("```") + 3
            json_end = response_text.find("```", json_start)
            response_text = response_text[json_start:json_end].strip()
        
        intent_data = json.loads(response_text)
        intent = intent_data.get("intent", "UNKNOWN")
        confidence = float(intent_data.get("confidence", 0.5))
        reasoning = intent_data.get("reasoning", "")
        
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        # Fallback to UNKNOWN if parsing fails
        print(f"Error parsing intent: {e}")
        intent = "UNKNOWN"
        confidence = 0.0
        reasoning = "Failed to parse intent classification"
    
    # Validate intent
    valid_intents = ["DOCUMENT_QA", "GENERAL_KNOWLEDGE", "STOCK_MARKET", "UNKNOWN"]
    if intent not in valid_intents:
        intent = "UNKNOWN"
        confidence = 0.0
    
    # Update state
    state["intent"] = intent
    state["confidence"] = confidence
    
    return state


def route_to_tool(state: AgentState) -> Literal["retrieve_documents", "search_wikipedia", "fetch_stock_data", "handle_unknown"]:
    """Route to appropriate tool based on intent."""
    intent = state["intent"]
    
    if intent == "DOCUMENT_QA":
        return "retrieve_documents"
    elif intent == "GENERAL_KNOWLEDGE":
        return "search_wikipedia"
    elif intent == "STOCK_MARKET":
        return "fetch_stock_data"
    else:
        return "handle_unknown"


def retrieve_documents_node(state: AgentState) -> AgentState:
    """Retrieve relevant documents using RAG."""
    user_message = state["user_message"]
    
    # Retrieve documents
    chunks = retrieve_documents(user_message)
    
    # Update state
    state["retrieved_chunks"] = chunks
    state["tool_used"] = "document_retriever"
    
    # Check if we have valid chunks
    if not chunks or len(chunks) == 0:
        state["tool_result"] = {"error": "No relevant documents found"}
    else:
        state["tool_result"] = {"chunks": chunks}
        # Extract sources
        sources = [chunk.get("document_name", "Unknown") for chunk in chunks]
        state["sources"] = list(set(sources))  # Unique sources
    
    return state


def search_wikipedia_node(state: AgentState) -> AgentState:
    """Search Wikipedia for general knowledge."""
    user_message = state["user_message"]
    
    # Search Wikipedia
    result = search_wikipedia(user_message)
    
    # Update state
    state["tool_used"] = "wikipedia"
    state["tool_result"] = result
    
    # Extract sources
    if result.get("success") and result.get("url"):
        state["sources"] = [result["url"]]
    else:
        state["sources"] = []
    
    return state


def fetch_stock_data_node(state: AgentState) -> AgentState:
    """Fetch stock market data."""
    user_message = state["user_message"]
    
    # Extract ticker from message using LLM
    extract_prompt = f"""Extract the stock ticker symbol from this query. Return ONLY the ticker symbol (e.g., AAPL, TSLA, GOOGL), not the company name.

Query: {user_message}

Examples:
- "What is the price of Apple stock?" → AAPL
- "Tesla stock price" → TSLA
- "How is Google doing?" → GOOGL
- "NIFTY performance" → ^NSEI

Return ONLY the ticker symbol, nothing else:"""
    
    try:
        response = llm.invoke([HumanMessage(content=extract_prompt)])
        ticker = response.content.strip().upper()
        
        # Validate it's a reasonable ticker (2-10 characters, alphanumeric)
        if not ticker or len(ticker) < 2 or len(ticker) > 10:
            ticker = "AAPL"  # Fallback
    except:
        # Fallback to simple extraction
        user_upper = user_message.upper()
        tickers = ["AAPL", "GOOGL", "TSLA", "MSFT", "AMZN", "META"]
        ticker = None
        for t in tickers:
            if t in user_upper:
                ticker = t
                break
        if not ticker:
            ticker = "AAPL"
    
    # Get stock data
    result = get_stock_price(ticker)
    
    # Update state
    state["tool_used"] = "stock_market"
    state["tool_result"] = result
    
    # Extract sources
    if result.get("success"):
        state["sources"] = [f"STOCK_API:{result.get('symbol', 'Unknown')}"]
    else:
        state["sources"] = []
    
    return state


def handle_unknown_node(state: AgentState) -> AgentState:
    """Handle unknown/unclear queries."""
    state["tool_used"] = None
    state["tool_result"] = {"intent": "UNKNOWN"}
    state["sources"] = []
    return state


def generate_answer_node(state: AgentState) -> AgentState:
    """Generate final answer using LLM with tool context."""
    intent = state["intent"]
    user_message = state["user_message"]
    conversation_history = format_conversation_history(state.get("messages", []))
    
    # Prepare context based on tool used
    retrieved_chunks_str = ""
    wikipedia_content_str = ""
    stock_data_str = ""
    
    if intent == "DOCUMENT_QA":
        chunks = state.get("retrieved_chunks", [])
        if chunks:
            retrieved_chunks_str = format_retrieved_chunks_for_llm(chunks)
        else:
            # No chunks found - document-only mode (no Wikipedia fallback)
            retrieved_chunks_str = ""
    
    elif intent == "GENERAL_KNOWLEDGE":
        wiki_result = state.get("tool_result", {})
        if wiki_result.get("success"):
            wikipedia_content_str = format_wikipedia_result(wiki_result)
        else:
            wikipedia_content_str = wiki_result.get("content", "No Wikipedia information available.")
    
    elif intent == "STOCK_MARKET":
        stock_result = state.get("tool_result", {})
        if stock_result.get("success"):
            stock_data_str = format_stock_result(stock_result)
        else:
            stock_data_str = stock_result.get("error", "Stock data not available.")
    
    # Get appropriate prompt
    # If DOCUMENT_QA fell back to Wikipedia, use GENERAL_KNOWLEDGE prompt
    actual_intent = intent
    if intent == "DOCUMENT_QA" and state.get("tool_used") == "wikipedia":
        actual_intent = "GENERAL_KNOWLEDGE"

    prompt = get_answer_prompt(
        intent=actual_intent,
        user_message=user_message,
        conversation_history=conversation_history,
        retrieved_chunks=retrieved_chunks_str,
        wikipedia_content=wikipedia_content_str,
        stock_data=stock_data_str
    )
    
    # Generate answer
    response = llm.invoke([HumanMessage(content=prompt)])
    answer = response.content
    
    # Special handling for DOCUMENT_QA: if no chunks found, force "Not found"
    # UNLESS we used Wikipedia fallback
    if intent == "DOCUMENT_QA" and state.get("tool_used") != "wikipedia":
        chunks = state.get("retrieved_chunks", [])
        if not chunks:
            answer = "Not found in the documents"
        # Removed redundant similarity check - filtering already done in search_documents()
    
    # Update state
    state["answer"] = answer
    state["timestamp"] = datetime.utcnow().isoformat()
    
    return state


def update_memory_node(state: AgentState) -> AgentState:
    """Update conversation memory in database."""
    session_id = state["session_id"]
    user_message = state["user_message"]
    answer = state["answer"]
    tool_used = state.get("tool_used")
    
    # Get database session
    db = next(get_db())
    
    # Add user message
    add_message(db, session_id, "user", user_message)
    
    # Add assistant message
    add_message(db, session_id, "assistant", answer, tool_used)
    
    # Check if we need to summarize (handled in message_history)
    from memory.message_history import summarize_old_messages
    summarize_old_messages(db, session_id, keep_recent=settings.max_messages_per_session)
    
    return state


# Create the graph
def create_graph() -> StateGraph:
    """Create and configure the LangGraph."""
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("load_memory", load_memory_node)
    workflow.add_node("classify_intent", classify_intent_node)
    workflow.add_node("retrieve_documents", retrieve_documents_node)
    workflow.add_node("search_wikipedia", search_wikipedia_node)
    workflow.add_node("fetch_stock_data", fetch_stock_data_node)
    workflow.add_node("handle_unknown", handle_unknown_node)
    workflow.add_node("generate_answer", generate_answer_node)
    workflow.add_node("update_memory", update_memory_node)
    
    # Set entry point
    workflow.set_entry_point("load_memory")
    
    # Add edges
    workflow.add_edge("load_memory", "classify_intent")
    
    # Conditional routing based on intent
    workflow.add_conditional_edges(
        "classify_intent",
        route_to_tool,
        {
            "retrieve_documents": "retrieve_documents",
            "search_wikipedia": "search_wikipedia",
            "fetch_stock_data": "fetch_stock_data",
            "handle_unknown": "handle_unknown"
        }
    )
    
    # All tool nodes lead to answer generation
    workflow.add_edge("retrieve_documents", "generate_answer")
    workflow.add_edge("search_wikipedia", "generate_answer")
    workflow.add_edge("fetch_stock_data", "generate_answer")
    workflow.add_edge("handle_unknown", "generate_answer")
    
    # Answer generation leads to memory update
    workflow.add_edge("generate_answer", "update_memory")
    
    # Memory update is the exit point
    workflow.add_edge("update_memory", END)
    
    return workflow.compile()


# Global graph instance
graph = create_graph()
