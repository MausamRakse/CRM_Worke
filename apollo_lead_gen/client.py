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

            if target_filters.job_titles:
                payload["person_titles"] = target_filters.job_titles
            if target_filters.locations:
                payload["organization_locations"] = target_filters.locations
            if target_filters.industry_targets:
                # Using organization_keyword_tags for industries is often more robust in Apollo API
                payload["organization_keyword_tags"] = target_filters.industry_targets
            if target_filters.company_sizes:
                payload["organization_num_employees_ranges"] = target_filters.company_sizes
            if target_filters.keywords:
                # Merge keywords into keyword_tags if they exist, or set them
                if "organization_keyword_tags" in payload:
                    payload["organization_keyword_tags"].extend(target_filters.keywords)
                else:
                    payload["organization_keyword_tags"] = target_filters.keywords

            logger.info(f"Fetching page {page} from Apollo API (Contacts Endpoint)...")
            data = self._make_request_with_retry("contacts/search", payload)

            contacts = data.get("contacts", [])
            if not contacts:
                logger.info("No more contacts found. Stopping extraction.")
                break

            for person in contacts:
                if len(leads) >= leads_needed:
                    break
                
                org = person.get("organization", {}) or {}

                lead = Lead(
                    company_name=org.get("name") or person.get("organization_name") or "Unknown",
                    industry=org.get("industry") or "Unknown",
                    website=org.get("website_url") or "Unknown",
                    company_size=f"{org.get('estimated_num_employees', 'Unknown')}",
                    location=f"{person.get('city') or org.get('city') or 'Unknown'}, {person.get('country') or org.get('country') or 'Unknown'}",
                    contact_name=f"{person.get('first_name', '')} {person.get('last_name', '')}".strip() or "Unknown",
                    job_title=person.get("title", "Unknown"),
                    email=person.get("email", "Not provided"),
                    phone=person.get("phone_number", org.get("phone", "Not provided")),
                    linkedin=person.get("linkedin_url", "Not provided")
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
