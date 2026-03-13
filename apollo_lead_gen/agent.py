"""
AIAgent: Parses natural language queries into structured LeadFilter objects.
Industry labels are matched to the INDUSTRY_TAXONOMY defined in client.py,
which maps them to exact Apollo.io API `organization_industries` values.
"""

import re
from typing import Dict, Any, List
from .models import LeadFilter


class AIAgent:
    """
    Interprets user requests and converts them into Apollo API filter objects.
    Uses deterministic rule-based parsing; can be extended with LLM support.
    """

    # Maps query keywords → canonical industry label used in INDUSTRY_TAXONOMY
    INDUSTRY_MAP: Dict[str, str] = {
        # Information Technology
        "information technology": "Information Technology",
        " it ": "Information Technology",
        "tech": "Information Technology",
        "software": "Information Technology",
        "computer software": "Information Technology",
        "it services": "Information Technology",
        # Artificial Intelligence
        "artificial intelligence": "Artificial Intelligence",
        " ai ": "Artificial Intelligence",
        "machine learning": "Artificial Intelligence",
        " ml ": "Artificial Intelligence",
        "deep learning": "Artificial Intelligence",
        "generative ai": "Artificial Intelligence",
        # FinTech
        "fintech": "FinTech",
        "financial technology": "FinTech",
        "neobank": "FinTech",
        "digital banking": "FinTech",
        "payments": "FinTech",
        "wealthtech": "FinTech",
        # Healthcare
        "healthcare": "Healthcare",
        "health care": "Healthcare",
        "hospital": "Healthcare",
        "medical": "Healthcare",
        "pharma": "Healthcare",
        "biotech": "Healthcare",
        "wellness": "Healthcare",
        # Education / EdTech
        "education": "Education",
        "edtech": "Education",
        "e-learning": "Education",
        "online learning": "Education",
        "university": "Education",
        "school": "Education",
        # Manufacturing
        "manufacturing": "Manufacturing",
        "industrial": "Manufacturing",
        "factory": "Manufacturing",
        # E-commerce
        "ecommerce": "E-commerce",
        "e-commerce": "E-commerce",
        "online store": "E-commerce",
        "online retail": "E-commerce",
        "marketplace": "E-commerce",
        # Marketing & Advertising
        "marketing": "Marketing & Advertising",
        "advertising": "Marketing & Advertising",
        "ad tech": "Marketing & Advertising",
        "adtech": "Marketing & Advertising",
        "digital marketing": "Marketing & Advertising",
        "pr": "Marketing & Advertising",
        # Real Estate
        "real estate": "Real Estate",
        "property": "Real Estate",
        "proptech": "Real Estate",
        "realty": "Real Estate",
        # Telecommunications
        "telecommunications": "Telecommunications",
        "telecom": "Telecommunications",
        "telecoms": "Telecommunications",
        "wireless": "Telecommunications",
        # Logistics & Supply Chain
        "logistics": "Logistics & Supply Chain",
        "supply chain": "Logistics & Supply Chain",
        "freight": "Logistics & Supply Chain",
        "shipping": "Logistics & Supply Chain",
        "warehouse": "Logistics & Supply Chain",
        "trucking": "Logistics & Supply Chain",
        # Automotive
        "automotive": "Automotive",
        "automobile": "Automotive",
        "car industry": "Automotive",
        "electric vehicle": "Automotive",
        "ev": "Automotive",
        # Energy & Utilities
        "energy": "Energy & Utilities",
        "utilities": "Energy & Utilities",
        "renewables": "Energy & Utilities",
        "solar": "Energy & Utilities",
        "oil": "Energy & Utilities",
        "gas": "Energy & Utilities",
        "cleantech": "Energy & Utilities",
        # Media & Entertainment
        "media": "Media & Entertainment",
        "entertainment": "Media & Entertainment",
        "streaming": "Media & Entertainment",
        "gaming": "Media & Entertainment",
        "music": "Media & Entertainment",
        "film": "Media & Entertainment",
        "broadcasting": "Media & Entertainment",
        # Agriculture
        "agriculture": "Agriculture",
        "agri": "Agriculture",
        "farming": "Agriculture",
        "agtech": "Agriculture",
        "food production": "Agriculture",
    }

    # Maps query keywords → canonical location string for Apollo
    LOCATION_MAP: Dict[str, str] = {
        "usa": "United States",
        "united states": "United States",
        "us": "United States",
        "america": "United States",
        "uk": "United Kingdom",
        "united kingdom": "United Kingdom",
        "britain": "United Kingdom",
        "canada": "Canada",
        "india": "India",
        "germany": "Germany",
        "australia": "Australia",
        "singapore": "Singapore",
        "uae": "United Arab Emirates",
        "dubai": "United Arab Emirates",
    }

    def __init__(self, use_llm: bool = False, model_api_key: str = None):
        self.use_llm = use_llm
        self.api_key = model_api_key

    def parse_user_query(self, query: str) -> LeadFilter:
        """
        Parse a natural language query into a LeadFilter object.
        Industry labels are matched to INDUSTRY_TAXONOMY keys in client.py.
        """
        query_lower = " " + query.lower() + " "

        # 1. Extract limit
        limit = 10
        limit_match = re.search(r"find\s+(\d+)", query_lower)
        if limit_match:
            limit = int(limit_match.group(1))

        # 2. Extract industries using longest-match approach
        industries: List[str] = []
        sorted_keys = sorted(self.INDUSTRY_MAP.keys(), key=len, reverse=True)
        for key in sorted_keys:
            if key in query_lower:
                label = self.INDUSTRY_MAP[key]
                if label not in industries:
                    industries.append(label)

        # 3. Extract locations
        locations: List[str] = []
        for key, val in self.LOCATION_MAP.items():
            if f" {key} " in query_lower or f" {key}," in query_lower:
                if val not in locations:
                    locations.append(val)

        # 4. Extract job titles
        job_titles: List[str] = []
        title_patterns = {
            r"\bceo\b": "CEO",
            r"\bcto\b": "CTO",
            r"\bcoo\b": "COO",
            r"\bcfo\b": "CFO",
            r"\bfounder\b": "Founder",
            r"\bco-founder\b": "Co-Founder",
            r"\bvp\b": "VP",
            r"\bdirector\b": "Director",
            r"\bmanager\b": "Manager",
            r"\bengineers?\b": "Engineer",
            r"\bdeveloper\b": "Developer",
            r"\bhead of\b": "Head",
        }
        for pattern, title in title_patterns.items():
            if re.search(pattern, query_lower):
                if title not in job_titles:
                    job_titles.append(title)

        # 5. Extract company size ranges (e.g. "50-200", "1000+")
        company_sizes: List[str] = []
        size_matches = re.findall(r"\b(\d+[-+]\d*)\b", query_lower)
        for match in size_matches:
            company_sizes.append(match)

        return LeadFilter(
            industry_targets=industries,
            locations=locations,
            company_sizes=company_sizes,
            job_titles=job_titles,
            keywords=[],
            limit=limit,
        )

    def parse_from_dict(self, params: dict) -> LeadFilter:
        """
        Build a LeadFilter directly from a structured dict (e.g., from a frontend form).
        Accepts canonical industry labels as-is without NLP parsing.

        Example:
            {
                "industries": ["Healthcare", "FinTech"],
                "locations": ["United States"],
                "job_titles": ["CEO", "Founder"],
                "company_sizes": ["10-50"],
                "limit": 20
            }
        """
        return LeadFilter(
            industry_targets=params.get("industries", []),
            locations=params.get("locations", []),
            company_sizes=params.get("company_sizes", []),
            job_titles=params.get("job_titles", []),
            keywords=params.get("keywords", []),
            limit=int(params.get("limit", 10)),
        )

    def generate_plan(self, query: str) -> str:
        """Return a human-readable description of what the agent will do."""
        filters = self.parse_user_query(query)
        return (
            f"Agent Action Plan:\n"
            f"  Goal       : Retrieve {filters.limit} leads\n"
            f"  Industries : {', '.join(filters.industry_targets) or 'Any'}\n"
            f"  Locations  : {', '.join(filters.locations) or 'Any'}\n"
            f"  Job Titles : {', '.join(filters.job_titles) or 'Any'}\n"
            f"  Sizes      : {', '.join(filters.company_sizes) or 'Any'}\n"
        )
