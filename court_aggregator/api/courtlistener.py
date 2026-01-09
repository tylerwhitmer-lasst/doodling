"""CourtListener API integration for fetching court documents."""

import requests
from typing import List, Dict, Optional, Any
from pathlib import Path
import logging
from tenacity import retry, stop_after_attempt, wait_exponential

from ..utils.config import config

logger = logging.getLogger(__name__)


class CourtListenerClient:
    """Client for interacting with the CourtListener API."""

    def __init__(self, api_key: Optional[str] = None):
        """Initialize CourtListener client.

        Args:
            api_key: CourtListener API key. If not provided, uses config.
        """
        self.api_key = api_key or config.courtlistener_api_key
        self.base_url = config.courtlistener_base_url
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Token {self.api_key}",
            "User-Agent": "CourtDocumentAggregator/0.1.0"
        })

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """Make a request to the CourtListener API with retry logic.

        Args:
            endpoint: API endpoint to call
            params: Query parameters

        Returns:
            JSON response as dictionary
        """
        url = f"{self.base_url}/{endpoint}/"
        response = self.session.get(
            url,
            params=params,
            timeout=config.request_timeout
        )
        response.raise_for_status()
        return response.json()

    def search_dockets(self, query: str, court: Optional[str] = None,
                      limit: int = 20) -> List[Dict[str, Any]]:
        """Search for dockets by query.

        Args:
            query: Search query string
            court: Optional court identifier to filter by
            limit: Maximum number of results to return

        Returns:
            List of docket dictionaries
        """
        params = {
            "q": query,
            "order_by": "dateFiled desc",
        }
        if court:
            params["court"] = court
        if limit:
            params["page_size"] = limit

        try:
            result = self._make_request("dockets", params=params)
            return result.get("results", [])
        except Exception as e:
            logger.error(f"Error searching dockets: {e}")
            return []

    def get_docket(self, docket_id: int) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific docket.

        Args:
            docket_id: CourtListener docket ID

        Returns:
            Docket dictionary or None if not found
        """
        try:
            return self._make_request(f"dockets/{docket_id}")
        except Exception as e:
            logger.error(f"Error fetching docket {docket_id}: {e}")
            return None

    def get_docket_entries(self, docket_id: int) -> List[Dict[str, Any]]:
        """Get all entries for a specific docket.

        Args:
            docket_id: CourtListener docket ID

        Returns:
            List of docket entry dictionaries
        """
        params = {"docket": docket_id, "page_size": 100}
        try:
            result = self._make_request("docket-entries", params=params)
            return result.get("results", [])
        except Exception as e:
            logger.error(f"Error fetching docket entries for {docket_id}: {e}")
            return []

    def get_documents_for_entry(self, entry_id: int) -> List[Dict[str, Any]]:
        """Get documents associated with a docket entry.

        Args:
            entry_id: Docket entry ID

        Returns:
            List of document dictionaries with download URLs
        """
        params = {"docket_entry": entry_id}
        try:
            result = self._make_request("recap-documents", params=params)
            return result.get("results", [])
        except Exception as e:
            logger.error(f"Error fetching documents for entry {entry_id}: {e}")
            return []

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def download_document(self, document_url: str, save_path: Path) -> bool:
        """Download a document from CourtListener.

        Args:
            document_url: URL to the document PDF
            save_path: Path where the document should be saved

        Returns:
            True if download successful, False otherwise
        """
        try:
            response = self.session.get(
                document_url,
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
            logger.error(f"Error downloading document from {document_url}: {e}")
            return False

    def get_case_documents(self, docket_id: int, download_dir: Optional[Path] = None) -> List[Path]:
        """Get all documents for a case and optionally download them.

        Args:
            docket_id: CourtListener docket ID
            download_dir: Directory to save documents. If None, don't download.

        Returns:
            List of paths to downloaded documents
        """
        downloaded_files = []
        entries = self.get_docket_entries(docket_id)

        for entry in entries:
            entry_id = entry.get("id")
            if not entry_id:
                continue

            documents = self.get_documents_for_entry(entry_id)
            for doc in documents:
                filepath_local = doc.get("filepath_local")
                if not filepath_local or not download_dir:
                    continue

                # Construct full URL
                doc_url = f"https://storage.courtlistener.com{filepath_local}"
                filename = Path(filepath_local).name
                save_path = download_dir / filename

                if self.download_document(doc_url, save_path):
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
            Dictionary mapping docket IDs to lists of downloaded file paths
        """
        dockets = self.search_dockets(query, limit=max_cases)
        results = {}

        for docket in dockets[:max_cases]:
            docket_id = docket.get("id")
            if not docket_id:
                continue

            logger.info(f"Processing docket {docket_id}: {docket.get('case_name', 'Unknown')}")
            files = self.get_case_documents(docket_id, download_dir)
            results[str(docket_id)] = files

        return results
