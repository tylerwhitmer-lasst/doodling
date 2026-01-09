"""DocketAlarm API integration for fetching court documents."""

import requests
from typing import List, Dict, Optional, Any
from pathlib import Path
import logging
from tenacity import retry, stop_after_attempt, wait_exponential

from ..utils.config import config

logger = logging.getLogger(__name__)


class DocketAlarmClient:
    """Client for interacting with the DocketAlarm API."""

    def __init__(self, api_key: Optional[str] = None):
        """Initialize DocketAlarm client.

        Args:
            api_key: DocketAlarm API key. If not provided, uses config.
        """
        self.api_key = api_key or config.docketalarm_api_key
        self.base_url = config.docketalarm_base_url
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "CourtDocumentAggregator/0.1.0",
            "Accept": "application/json"
        })

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _make_request(self, endpoint: str, method: str = "GET",
                      params: Optional[Dict] = None, json_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Make a request to the DocketAlarm API with retry logic.

        Args:
            endpoint: API endpoint to call
            method: HTTP method (GET, POST, etc.)
            params: Query parameters
            json_data: JSON body for POST requests

        Returns:
            JSON response as dictionary
        """
        url = f"{self.base_url}/{endpoint}"
        response = self.session.request(
            method,
            url,
            params=params,
            json=json_data,
            timeout=config.request_timeout
        )
        response.raise_for_status()
        return response.json()

    def search_cases(self, query: str, court: Optional[str] = None,
                    limit: int = 20) -> List[Dict[str, Any]]:
        """Search for cases by query.

        Args:
            query: Search query string
            court: Optional court identifier to filter by
            limit: Maximum number of results to return

        Returns:
            List of case dictionaries
        """
        params = {
            "q": query,
            "limit": limit
        }
        if court:
            params["court"] = court

        try:
            result = self._make_request("search", params=params)
            return result.get("cases", [])
        except Exception as e:
            logger.error(f"Error searching cases: {e}")
            return []

    def get_case(self, case_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific case.

        Args:
            case_id: DocketAlarm case ID

        Returns:
            Case dictionary or None if not found
        """
        try:
            return self._make_request(f"cases/{case_id}")
        except Exception as e:
            logger.error(f"Error fetching case {case_id}: {e}")
            return None

    def get_docket(self, case_id: str) -> Optional[Dict[str, Any]]:
        """Get the docket for a specific case.

        Args:
            case_id: DocketAlarm case ID

        Returns:
            Docket dictionary with entries or None if not found
        """
        try:
            return self._make_request(f"cases/{case_id}/docket")
        except Exception as e:
            logger.error(f"Error fetching docket for case {case_id}: {e}")
            return None

    def get_documents(self, case_id: str) -> List[Dict[str, Any]]:
        """Get list of documents for a case.

        Args:
            case_id: DocketAlarm case ID

        Returns:
            List of document dictionaries
        """
        try:
            result = self._make_request(f"cases/{case_id}/documents")
            return result.get("documents", [])
        except Exception as e:
            logger.error(f"Error fetching documents for case {case_id}: {e}")
            return []

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def download_document(self, case_id: str, document_id: str,
                         save_path: Path) -> bool:
        """Download a document from DocketAlarm.

        Args:
            case_id: DocketAlarm case ID
            document_id: Document ID within the case
            save_path: Path where the document should be saved

        Returns:
            True if download successful, False otherwise
        """
        try:
            endpoint = f"cases/{case_id}/documents/{document_id}/download"
            response = self.session.get(
                f"{self.base_url}/{endpoint}",
                timeout=config.request_timeout,
                stream=True
            )
            response.raise_for_status()

            with open(save_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            logger.info(f"Downloaded document to {save_path}")
            return True
        except Exception as e:
            logger.error(f"Error downloading document {document_id} from case {case_id}: {e}")
            return False

    def get_case_documents(self, case_id: str, download_dir: Optional[Path] = None) -> List[Path]:
        """Get all documents for a case and optionally download them.

        Args:
            case_id: DocketAlarm case ID
            download_dir: Directory to save documents. If None, don't download.

        Returns:
            List of paths to downloaded documents
        """
        downloaded_files = []
        documents = self.get_documents(case_id)

        for doc in documents:
            doc_id = doc.get("id")
            filename = doc.get("filename", f"doc_{doc_id}.pdf")

            if not doc_id or not download_dir:
                continue

            save_path = download_dir / filename

            if self.download_document(case_id, doc_id, save_path):
                downloaded_files.append(save_path)

        return downloaded_files

    def search_and_download(self, query: str, download_dir: Optional[Path] = None,
                           max_cases: int = 5) -> Dict[str, List[Path]]:
        """Search for cases and download their documents.

        Args:
            query: Search query
            download_dir: Directory to save documents
            max_cases: Maximum number of cases to process

        Returns:
            Dictionary mapping case IDs to lists of downloaded file paths
        """
        cases = self.search_cases(query, limit=max_cases)
        results = {}

        for case in cases[:max_cases]:
            case_id = case.get("id")
            if not case_id:
                continue

            logger.info(f"Processing case {case_id}: {case.get('title', 'Unknown')}")
            files = self.get_case_documents(case_id, download_dir)
            results[case_id] = files

        return results

    def get_party_cases(self, party_name: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Search for cases involving a specific party.

        Args:
            party_name: Name of the party to search for
            limit: Maximum number of results

        Returns:
            List of case dictionaries
        """
        params = {
            "party": party_name,
            "limit": limit
        }

        try:
            result = self._make_request("search/party", params=params)
            return result.get("cases", [])
        except Exception as e:
            logger.error(f"Error searching for party {party_name}: {e}")
            return []
