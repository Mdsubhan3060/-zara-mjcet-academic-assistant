import os
from tavily import TavilyClient

client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

NEWS_KEYWORDS = [
    "scholarship", "internship", "fellowship", "stipend",
    "job", "placement", "opportunity", "apply", "hiring",
    "campus recruitment", "off campus", "hackathon", "contest"
]

def is_news_question(question: str) -> bool:
    q = question.lower()
    return any(kw in q for kw in NEWS_KEYWORDS)


def news_agent(user_question: str) -> dict:
    try:
        query = f"{user_question} for engineering students India 2026"

        response = client.search(
            query=query,
            search_depth="advanced",
            max_results=5,
            include_answer=True,
        )

        tavily_summary = response.get("answer", "")
        results = response.get("results", [])

        if not results:
            return {
                "answer": "I couldn't find any current opportunities. Try internshala.com or buddy4study.com directly.",
                "results": [],
                "success": False,
                "type": "news"
            }

        answer_lines = []
        if tavily_summary:
            answer_lines.append(f"{tavily_summary}\n")

        answer_lines.append("Here's what I found for you:\n")
        for i, r in enumerate(results[:5], 1):
            title   = r.get("title", "Opportunity")
            url     = r.get("url", "")
            snippet = r.get("content", "")[:180].strip()
            answer_lines.append(f"**{i}. {title}**\n{snippet}...\n🔗 {url}\n")

        return {
            "answer": "\n".join(answer_lines),
            "results": results,
            "success": True,
            "type": "news"
        }

    except Exception as e:
        return {
            "answer": f"News agent error: {str(e)}",
            "results": [],
            "success": False,
            "type": "news"
        }