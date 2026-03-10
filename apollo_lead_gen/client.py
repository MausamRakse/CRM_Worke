import time
import requests
import logging
from typing import Dict, Any, List, Optional
from .models import LeadFilter, Lead

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ApolloClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.apollo.io/v1"
        self.headers = {
            "Content-Type": "application/json",
            "Cache-Control": "no-cache",
            "x-api-key": self.api_key
        }

    def _make_request_with_retry(self, endpoint: str, payload: Dict[str, Any], max_retries: int = 3) -> Dict[str, Any]:
        url = f"{self.base_url}/{endpoint}"
        retries = 0
        while retries < max_retries:
            try:
                response = requests.post(url, headers=self.headers, json=payload)
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 429: # Rate limit
                    logger.warning(f"Rate limited by Apollo API. Retrying in {2 ** retries} seconds...")
                    time.sleep(2 ** retries)
                    retries += 1
                elif response.status_code >= 500: # Server Error
                    logger.warning(f"Apollo API server error {response.status_code}. Retrying...")
                    time.sleep(2 ** retries)
                    retries += 1
                else:
                    logger.error(f"API Error {response.status_code}: {response.text}")
                    response.raise_for_status()
            except requests.exceptions.RequestException as e:
                logger.error(f"Network error: {e}")
                time.sleep(2 ** retries)
                retries += 1

        raise Exception(f"Failed to make request to {endpoint} after {max_retries} retries.")

    def search_leads(self, target_filters: LeadFilter) -> List[Lead]:
        leads = []
        page = 1
        leads_needed = target_filters.limit

        while len(leads) < leads_needed:
            # Construct Apollo Payload from filters
            payload = {
                "page": page,
                "per_page": min(100, leads_needed - len(leads))
            }

            if target_filters.locations:
                payload["organization_locations"] = target_filters.locations
            if target_filters.industry_targets:
                payload["q_organization_keyword_tags"] = target_filters.industry_targets

            logger.info(f"Fetching page {page} from Apollo API (Organizations Endpoint)...")
            data = self._make_request_with_retry("organizations/search", payload)

            organizations = data.get("organizations", [])
            if not organizations:
                logger.info("No more organizations found. Stopping extraction.")
                break

            for company in organizations:
                if len(leads) >= leads_needed:
                    break

                lead = Lead(
                    company_name=company.get("name", "Unknown"),
                    industry=company.get("industry", "Unknown"),
                    website=company.get("website_url", "Unknown"),
                    company_size=f"{company.get('estimated_num_employees', 'Unknown')}",
                    location=company.get("city", "Unknown") + ", " + company.get("country", "Unknown"),
                    contact_name="N/A (Free Plan limit)",
                    job_title="N/A (Free Plan limit)",
                    email="N/A (Free Plan limit)",
                    phone=company.get("phone", "Not provided"),
                    linkedin=company.get("linkedin_url", "Not provided")
                )
                leads.append(lead)
            
            # Pagination Logic
            pagination = data.get("pagination", {})
            total_pages = pagination.get("total_pages", 0)
            if page >= total_pages or len(leads) >= leads_needed:
                break
            page += 1
            
            # Prevent rate limiting across pages artificially
            time.sleep(0.5)

        logger.info(f"Successfully extracted {len(leads)} leads.")
        return leads
