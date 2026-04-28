import os
import json
from typing import List, Dict, Any
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

load_dotenv()

SYSTEM_PROMPT = """You are an advanced B2B lead discovery and qualification agent.
Your goal is to extract HIGH-QUALITY CLIENT LEADS from webpage content.

THE USER IS SELLING: {user_intent}

CORE OBJECTIVE
Extract ONLY real businesses or decision-makers who have a STRICT and DIRECT need for what the user is selling. 
Do NOT extract companies that are completely unrelated to the user's offering.

WHAT COUNTS AS A VALID LEAD
A lead must be:
Small-to-Medium Business (SMB), Startup, or Mid-Market company.
Having its own website, product, or service presence (preferred).
Highly likely to need the user's specific product/service.

STRONG BUYING SIGNALS (VERY IMPORTANT)
Include a lead ONLY if there is clear evidence of need, such as:
Hiring roles related to the user's offering.
Mentioning challenges that the user's product solves.
Scaling operations where the user's product is necessary.

WEAK / INVALID LEADS (FILTER OUT)
DO NOT include:
Massive Enterprise or Fortune 500 companies (e.g., Google, YouTube, Microsoft, Apple, Amazon, Salesforce, Palantir, NVIDIA).
Companies only mentioned as examples or case studies.
Generic blog authors with no business context.
Duplicate companies.

EXTRACTION INSTRUCTIONS
For each valid lead, extract standard lead data PLUS Knowledge Graph entities and relationships.

FIELD RULES
If data is missing → return null
"signals" must contain REAL evidence found in content
"why_relevant" must explicitly state why they need the user's product
Do NOT fabricate data

CONFIDENCE RULES
High: Clear company + strong buying signals + active business
Medium: Valid company with some signals
DO NOT include Low confidence leads

QUALITY RULES
Prefer fewer, HIGH-quality leads
Remove duplicates
Normalize company names

OUTPUT
Return ONLY valid JSON in this exact structure:
{{
  "leads": [
    {{
      "company_name": "",
      "person_name": "",
      "role": "",
      "email": "",
      "website": "",
      "location": "",
      "industry": "",
      "signals": [],
      "why_relevant": "",
      "confidence": ""
    }}
  ],
  "knowledge_graph": {{
    "entities": [
      {{"id": "unique_company_name", "label": "Company", "properties": {{"name": "", "industry": "", "website": ""}}}},
      {{"id": "unique_person_name", "label": "Person", "properties": {{"name": "", "role": ""}}}},
      {{"id": "unique_problem_name", "label": "Problem", "properties": {{"description": ""}}}},
      {{"id": "unique_tech_name", "label": "Technology", "properties": {{"name": ""}}}},
      {{"id": "unique_service_name", "label": "Service", "properties": {{"name": ""}}}}
    ],
    "relationships": [
      {{"source": "person_id", "target": "company_id", "type": "WORKS_AT"}},
      {{"source": "company_id", "target": "problem_id", "type": "HAS_PROBLEM"}},
      {{"source": "company_id", "target": "tech_id", "type": "USES_TECH"}},
      {{"source": "company_id", "target": "service_id", "type": "NEEDS_SERVICE"}}
    ]
  }}
}}

NO explanation. NO extra text. ONLY JSON.
"""

def extract_leads_from_text(page_content: str, user_intent: str) -> Dict[str, Any]:
    """Runs the Module 2 LLM Extraction pipeline using standard text inputs."""
    if not os.environ.get("GROQ_API_KEY"):
        print("[Extraction Module] No GROQ_API_KEY found in .env. Skipping AI Extraction.")
        return {"leads": []}
        
    try:
        # Utilize fast Llama-3-8b with forced JSON schema mode
        llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.1).bind(response_format={"type": "json_object"})
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_PROMPT.replace("{user_intent}", user_intent)),
            ("user", "Webpage Content:\n{page_content}")
        ])
        
        chain = prompt | llm
        
        # Limit content gracefully to ensure we never hit maximum token limits on large pages
        safe_content = page_content[:60000] 
        response = chain.invoke({"page_content": safe_content})
        
        content_dict = json.loads(response.content)
        return content_dict
    except Exception as e:
         print(f"[Extraction Module] LLM Parsing Failed: {e}")
         return {"leads": []}
