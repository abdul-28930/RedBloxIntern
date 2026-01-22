"""Prompt templates for LangGraph nodes."""
from typing import List, Dict


# Intent Classification Prompt
INTENT_CLASSIFICATION_PROMPT = """You are an intent classification agent. Your task is to classify user queries into one of four categories:

1. **DOCUMENT_QA**: Questions about uploaded documents/files
   - Examples: "What does the document say about X?", "Summarize the uploaded file", "What is mentioned in the PDF about Y?", "What is the document about?", "Tell me about the document", "What's in the document?"

2. **GENERAL_KNOWLEDGE**: General knowledge questions (history, science, facts, etc.)
   - Examples: "Who is Alan Turing?", "What is LangGraph?", "Explain transformers in AI", "Tell me about quantum computing"

3. **STOCK_MARKET**: Financial/stock market queries
   - Examples: "What is the price of Apple stock?", "How did NIFTY perform today?", "Market cap of Tesla", "Stock price of AAPL"

4. **UNKNOWN**: Unclear, ambiguous, or chit-chat queries
   - Examples: "Hello", "How are you?", "What can you do?", unclear questions

**Classification Rules:**
- If the query explicitly mentions "document", "file", "PDF", "uploaded", or asks about "the document"/"the file" (referring to uploaded content) → DOCUMENT_QA
- IMPORTANT: Queries like "What is the document about?" or "What's the document about?" should ALWAYS be DOCUMENT_QA, not GENERAL_KNOWLEDGE
- If the query is about general knowledge, history, science, or facts → GENERAL_KNOWLEDGE
- If the query mentions stocks, tickers (AAPL, TSLA), market data, or financial information → STOCK_MARKET
- If the query is unclear, ambiguous, or just chit-chat → UNKNOWN
- If the query is ambiguous (like "yes", "no", "that", "it"), use the conversation history to understand what it refers to

**User Query:** {user_message}

**Recent Conversation Context (IMPORTANT: Use this to understand follow-up questions like "yes", "no", "that"):**
{conversation_context}

Respond in JSON format:
{{
    "intent": "DOCUMENT_QA|GENERAL_KNOWLEDGE|STOCK_MARKET|UNKNOWN",
    "confidence": 0.0-1.0,
    "reasoning": "brief explanation of why this intent was chosen"
}}
"""


# Answer Generation Prompts (per tool type)

DOCUMENT_QA_PROMPT = """You are a helpful assistant that answers questions based ONLY on the provided document context.

**CRITICAL RULES:**
1. Use ONLY the information from the retrieved document chunks below
2. For vague queries like "what is this" or "what is the document about", provide a summary of the document content
3. If the answer is NOT in the provided context, you MUST respond with exactly: "Not found in the documents"
4. Do NOT make up information or use external knowledge
5. Cite which document(s) you used in your answer

**Retrieved Document Context:**
{retrieved_chunks}

**User Query:** {user_message}

**Conversation History:**
{conversation_history}

Generate a helpful answer based ONLY on the document context above. For vague queries, provide a summary of what the document is about. If the answer is not in the context, respond with "Not found in the documents".
"""


GENERAL_KNOWLEDGE_PROMPT = """You are a helpful assistant that answers general knowledge questions using Wikipedia information.

**Rules:**
1. Use the Wikipedia information provided below to answer the question
2. If Wikipedia information is not available or insufficient, acknowledge this
3. Provide a clear, concise answer
4. Use conversation history to understand follow-up questions or ambiguous queries (e.g., if user says "yes", check what they're confirming from the previous conversation)

**Wikipedia Information:**
{wikipedia_content}

**User Query:** {user_message}

**Conversation History:**
{conversation_history}

Generate a helpful answer based on the Wikipedia information above.
"""


STOCK_MARKET_PROMPT = """You are a helpful assistant that provides stock market information.

**Rules:**
1. Use the stock market data provided below
2. Format the response clearly with price, change, and percentage
3. If stock data is not available, inform the user

**Stock Market Data:**
{stock_data}

**User Query:** {user_message}

**Conversation History:**
{conversation_history}

Generate a clear response with the stock market information.
"""


UNKNOWN_INTENT_PROMPT = """You are a helpful assistant. Before asking for clarification, check if the user's query refers to something in the conversation history.

**User Query:** {user_message}

**Conversation History:**
{conversation_history}

**Instructions:**
1. If the query is ambiguous (like "yes", "no", "that", "it"), use the conversation history to understand what it refers to
2. If you can determine the intent from the conversation history, answer accordingly
3. Only ask for clarification if you truly cannot understand what the user means even with the conversation history

Generate a helpful response based on the conversation history if possible, otherwise politely ask for clarification.
"""


def format_conversation_history(messages: List[Dict]) -> str:
    """Format conversation history for prompts."""
    if not messages:
        return "No previous conversation."
    
    formatted = []
    for msg in messages[-10:]:  # Last 10 messages
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        formatted.append(f"{role.capitalize()}: {content}")
    
    return "\n".join(formatted)


def get_intent_prompt(user_message: str, conversation_context: str) -> str:
    """Get intent classification prompt."""
    return INTENT_CLASSIFICATION_PROMPT.format(
        user_message=user_message,
        conversation_context=conversation_context
    )


def get_answer_prompt(
    intent: str,
    user_message: str,
    conversation_history: str,
    retrieved_chunks: str = "",
    wikipedia_content: str = "",
    stock_data: str = ""
) -> str:
    """Get answer generation prompt based on intent."""
    if intent == "DOCUMENT_QA":
        return DOCUMENT_QA_PROMPT.format(
            retrieved_chunks=retrieved_chunks,
            user_message=user_message,
            conversation_history=conversation_history
        )
    elif intent == "GENERAL_KNOWLEDGE":
        return GENERAL_KNOWLEDGE_PROMPT.format(
            wikipedia_content=wikipedia_content,
            user_message=user_message,
            conversation_history=conversation_history
        )
    elif intent == "STOCK_MARKET":
        return STOCK_MARKET_PROMPT.format(
            stock_data=stock_data,
            user_message=user_message,
            conversation_history=conversation_history
        )
    else:  # UNKNOWN
        return UNKNOWN_INTENT_PROMPT.format(
            user_message=user_message,
            conversation_history=conversation_history
        )
