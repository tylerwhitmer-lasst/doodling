"""LexisNexis API integration for searching and retrieving court documents."""

import requests
from typing import List, Dict, Optional, Any
from pathlib import Path
import logging
from tenacity import retry, stop_after_attempt, wait_exponential

from ..utils.config import config

logger = logging.getLogger(__name__)


class LexisClient:
    """Client for interacting with the LexisNexis API."""

    def __init__(self, api_key: Optional[str] = None,
                 client_id: Optional[str] = None,
                 client_secret: Optional[str] = None):
        """Initialize Lexis client.

        Args:
            api_key: Lexis API key (for API key auth)
            client_id: Lexis client ID (for OAuth2)
            client_secret: Lexis client secret (for OAuth2)
        """
        self.api_key = api_key or config.lexis_api_key
        self.client_id = client_id or config.lexis_client_id
        self.client_secret = client_secret or config.lexis_client_secret
        self.base_url = config.lexis_base_url
        self.session = requests.Session()
        self.access_token = None

        # Set up authentication
        self._setup_auth()

    def _setup_auth(self):
        """Set up authentication headers based on available credentials."""
        if self.api_key:
            # API Key authentication
            self.session.headers.update({
                "X-API-Key": self.api_key,
                "User-Agent": "CourtDocumentAggregator/0.1.0",
                "Accept": "application/json"
            })
        elif self.client_id and self.client_secret:
            # OAuth2 authentication
            self._get_access_token()
        else:
            logger.warning("No Lexis credentials configured")

    def _get_access_token(self):
        """Obtain OAuth2 access token."""
        try:
            token_url = f"{self.base_url}/oauth2/token"
            data = {
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret
            }
            response = requests.post(token_url, data=data, timeout=config.request_timeout)
            response.raise_for_status()
            token_data = response.json()
            self.access_token = token_data.get("access_token")

            self.session.headers.update({
                "Authorization": f"Bearer {self.access_token}",
                "User-Agent": "CourtDocumentAggregator/0.1.0",
                "Accept": "application/json"
            })
            logger.info("Successfully obtained Lexis access token")
        except Exception as e:
            logger.error(f"Error obtaining Lexis access token: {e}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _make_request(self, endpoint: str, method: str = "GET",
                      params: Optional[Dict] = None, json_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Make a request to the Lexis API with retry logic.

        Args:
            endpoint: API endpoint to call
            method: HTTP method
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

    def search_cases(self, query: str, jurisdiction: Optional[str] = None,
                    limit: int = 20) -> List[Dict[str, Any]]:
        """Search for cases in LexisNexis.

        Args:
            query: Search query string
            jurisdiction: Optional jurisdiction filter
            limit: Maximum number of results

        Returns:
            List of case dictionaries
        """
        search_params = {
            "q": query,
            "pageSize": limit
        }
        if jurisdiction:
            search_params["jurisdiction"] = jurisdiction

        try:
            result = self._make_request("legal/v1/search", params=search_params)
            return result.get("results", [])
        except Exception as e:
            logger.error(f"Error searching Lexis cases: {e}")
            return []

    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific document.

        Args:
            document_id: Lexis document ID

        Returns:
            Document dictionary or None if not found
        """
        try:
            return self._make_request(f"legal/v1/documents/{document_id}")
        except Exception as e:
            logger.error(f"Error fetching document {document_id}: {e}")
            return None

    def get_document_text(self, document_id: str) -> Optional[str]:
        """Get the full text of a document.

        Args:
            document_id: Lexis document ID

        Returns:
            Document text or None if not found
        """
        try:
            result = self._make_request(f"legal/v1/documents/{document_id}/text")
            return result.get("text")
        except Exception as e:
            logger.error(f"Error fetching document text for {document_id}: {e}")
            return None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def download_document(self, document_id: str, save_path: Path,
                         format: str = "pdf") -> bool:
        """Download a document from Lexis.

        Args:
            document_id: Lexis document ID
            save_path: Path where the document should be saved
            format: Document format (pdf, docx, txt)

        Returns:
            True if download successful, False otherwise
        """
        try:
            endpoint = f"legal/v1/documents/{document_id}/download"
            params = {"format": format}
            response = self.session.get(
                f"{self.base_url}/{endpoint}",
                params=params,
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
            logger.error(f"Error downloading document {document_id}: {e}")
            return False

    def search_and_download(self, query: str, download_dir: Optional[Path] = None,
                           max_documents: int = 5) -> List[Path]:
        """Search for documents and download them.

        Args:
            query: Search query
            download_dir: Directory to save documents
            max_documents: Maximum number of documents to download

        Returns:
            List of paths to downloaded documents
        """
        cases = self.search_cases(query, limit=max_documents)
        downloaded_files = []

        for case in cases[:max_documents]:
            doc_id = case.get("documentId")
            if not doc_id or not download_dir:
                continue

            filename = f"lexis_{doc_id}.pdf"
            save_path = download_dir / filename

            if self.download_document(doc_id, save_path):
                downloaded_files.append(save_path)

        return downloaded_files
