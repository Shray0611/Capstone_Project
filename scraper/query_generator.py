import os
import json
from typing import List
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

load_dotenv()

QUERY_GEN_PROMPT = """You are an expert B2B search query generation agent.

Your job is to convert a simple business intent into high-quality search queries that will help discover potential client leads.

OBJECTIVE
Generate search queries that will help find Small-to-Medium Businesses (SMBs), Startups, and Mid-Market companies that are highly likely to NEED the specific product or service the user is selling.

IMPORTANT PRINCIPLE
The user describes what they SELL.
You must generate queries to find SMBs/Startups that may NEED those services.
Avoid queries that would return massive tech giants (like YouTube, Google, Microsoft) or generic directories.

QUERY STRATEGY
Generate queries using these patterns:
Hiring signals:
startups hiring [related role]
mid-sized companies hiring [related role]
Growth signals:
fast growing startups needing [service]
funded startups looking for [service]
Problem-based:
smb struggling with [problem your product solves]
scaling challenges in startups [domain]

RULES
Generate 3 to 4 queries
Queries must be short, realistic Google searches
DO NOT include:
"how to"
"tips"
"guide"
"tutorial"
"blog"
Focus on discovering REAL companies, not content

OUTPUT FORMAT
Return ONLY a JSON array:
[
"query 1",
"query 2",
"query 3",
"query 4"
]

NO explanation.
NO extra text.
ONLY JSON.
"""

def generate_queries(user_input: str) -> List[str]:
    """Converts user business intent into a list of high-quality search queries using Groq."""
    if not os.environ.get("GROQ_API_KEY"):
        print("[Query Gen] No GROQ_API_KEY found. Using raw input as query.")
        return [user_input]
        
    try:
        llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.7)
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", QUERY_GEN_PROMPT),
            ("user", "User Intent:\n{user_input}")
        ])
        
        chain = prompt | llm
        response = chain.invoke({"user_input": user_input})
        
        # Clean potential markdown if LLM forgot instructions
        content = response.content.strip()
        if content.startswith("```json"):
            content = content[7:-3].strip()
        elif content.startswith("```"):
            content = content[3:-3].strip()
            
        queries = json.loads(content)
        return queries if isinstance(queries, list) else [user_input]
    except Exception as e:
        print(f"[Query Gen] Failed to generate queries: {e}")
        return [user_input]
