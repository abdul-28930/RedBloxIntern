"""Wikipedia tool for general knowledge queries."""
import wikipedia
from typing import Dict, Optional


def search_wikipedia(query: str, max_chars: int = 500) -> Dict:
    """
    Search Wikipedia for information about a topic.
    
    Args:
        query: Search query
        max_chars: Maximum characters to return (default 500)
    
    Returns:
        Dict with:
        - content: Wikipedia summary text
        - title: Article title
        - url: Article URL
        - success: Boolean indicating if search was successful
    """
    try:
        # Set language (optional, defaults to English)
        wikipedia.set_lang("en")
        
        # Step 1: Try direct page lookup first (best for exact matches)
        try:
            page = wikipedia.page(query, auto_suggest=True)
            summary = page.summary[:max_chars]
            return {
                "content": summary,
                "title": page.title,
                "url": page.url,
                "success": True
            }
        except (wikipedia.exceptions.PageError, wikipedia.exceptions.DisambiguationError):
            # Step 2: Try suggestions for better matching
            suggestions = wikipedia.suggest(query)
            if suggestions:
                try:
                    page = wikipedia.page(suggestions, auto_suggest=False)
                    summary = page.summary[:max_chars]
                    return {
                        "content": summary,
                        "title": page.title,
                        "url": page.url,
                        "success": True
                    }
                except:
                    pass  # Fall through to search
        
        # Step 3: Fallback to search with multiple results
        search_results = wikipedia.search(query, results=3)
        
        if not search_results:
            return {
                "content": f"No Wikipedia article found for '{query}'.",
                "title": None,
                "url": None,
                "success": False
            }
        
        # Get the first search result
        page_title = search_results[0]
        page = wikipedia.page(page_title, auto_suggest=True)
        
        # Extract summary (first max_chars characters)
        summary = page.summary[:max_chars]
        
        return {
            "content": summary,
            "title": page.title,
            "url": page.url,
            "success": True
        }
        
    except wikipedia.exceptions.DisambiguationError as e:
        # If disambiguation, use the first option
        try:
            page = wikipedia.page(e.options[0], auto_suggest=False)
            summary = page.summary[:max_chars]
            return {
                "content": summary,
                "title": page.title,
                "url": page.url,
                "success": True
            }
        except Exception as e2:
            return {
                "content": f"Error accessing Wikipedia: {str(e2)}",
                "title": None,
                "url": None,
                "success": False
            }
    
    except wikipedia.exceptions.PageError:
        return {
            "content": f"Wikipedia page not found for '{query}'.",
            "title": None,
            "url": None,
            "success": False
        }
    
    except Exception as e:
        return {
            "content": f"Error searching Wikipedia: {str(e)}",
            "title": None,
            "url": None,
            "success": False
        }


def format_wikipedia_result(result: Dict) -> str:
    """Format Wikipedia result as context string for LLM."""
    if not result.get("success"):
        return result.get("content", "No Wikipedia information available.")
    
    formatted = f"Wikipedia Information:\n"
    formatted += f"Source: {result['title']}\n"
    formatted += f"URL: {result['url']}\n"
    formatted += f"Content: {result['content']}\n"
    
    return formatted
