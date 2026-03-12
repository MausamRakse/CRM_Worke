import json
import re
from typing import Dict, Any, List
from .models import LeadFilter

class AIAgent:
    """
    Simulates the AI Agent responsible for interpreting user requests 
    and converting them into Apollo API filters.
    In a true production environment, this would call an LLM API 
    (e.g., OpenAI/Gemini) with a system prompt to extract structured JSON.
    """
    
    def __init__(self, use_llm: bool = False, model_api_key: str = None):
        self.use_llm = use_llm
        self.api_key = model_api_key

    def parse_user_query(self, query: str) -> LeadFilter:
        """
        Parses a natural language query into a LeadFilter object.
        Using regex/heuristics for demonstration without making an external LLM call.
        """
        query_lower = query.lower()
        
        # 1. Extract Limit
        limit = 10
        limit_match = re.search(r'find (\d+) leads', query_lower)
        if limit_match:
            limit = int(limit_match.group(1))
            
        # 2. Extract Industries
        industries = []
        if 'software' in query_lower: industries.append('Software')
        if 'finance' in query_lower: industries.append('Finance')
        if 'banking' in query_lower: industries.append('Banking')
        if 'saas' in query_lower: industries.append('SaaS')
        if 'fintech' in query_lower: industries.append('FinTech')
            
        # 3. Extract Locations
        locations = []
        if 'usa' in query_lower: locations.append('United States')
        if 'uk' in query_lower: locations.append('United Kingdom')
        if 'canada' in query_lower: locations.append('Canada')
            
        # 4. Extract Job Titles
        job_titles = []
        if 'ceo' in query_lower or 'ceos' in query_lower: job_titles.append('CEO')
        if 'founder' in query_lower or 'founders' in query_lower or 'cofounder' in query_lower or 'co-founder' in query_lower: job_titles.append('Founder')
        if 'sales manager' in query_lower or 'sales managers' in query_lower: job_titles.append('Sales Manager')
        if 'cto' in query_lower: job_titles.append('CTO')

        # 5. Extract Company Sizes
        company_sizes = []
        size_match = re.search(r'company size (\d+(?:-\d+|[+]))', query_lower)
        if size_match:
            company_sizes.append(size_match.group(1))
            
        return LeadFilter(
            industry_targets=industries,
            locations=locations,
            company_sizes=company_sizes,
            job_titles=job_titles,
            limit=limit
        )

    def generate_plan(self, query: str) -> str:
        """
        Returns a human readable text defining what the agent will do.
        """
        filters = self.parse_user_query(query)
        plan = f"Agent Action Plan:\n"
        plan += f"Goal: Retrieve {filters.limit} leads.\n"
        plan += f"Target Industries: {', '.join(filters.industry_targets) or 'Any'}\n"
        plan += f"Target Locations: {', '.join(filters.locations) or 'Any'}\n"
        plan += f"Target Job Titles: {', '.join(filters.job_titles) or 'Any'}\n"
        plan += f"Company Sizes: {', '.join(filters.company_sizes) or 'Any'}\n"
        return plan
