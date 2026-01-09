"""Lexis Vault integration for uploading and organizing court documents."""

import requests
from typing import List, Dict, Optional, Any
from pathlib import Path
import logging
from tenacity import retry, stop_after_attempt, wait_exponential

from ..utils.config import config

logger = logging.getLogger(__name__)


class LexisVaultClient:
    """Client for uploading documents to Lexis Vault."""

    def __init__(self, api_key: Optional[str] = None,
                 client_id: Optional[str] = None,
                 client_secret: Optional[str] = None):
        """Initialize Lexis Vault client.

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
            self.session.headers.update({
                "X-API-Key": self.api_key,
                "User-Agent": "CourtDocumentAggregator/0.1.0"
            })
        elif self.client_id and self.client_secret:
            self._get_access_token()
        else:
            logger.warning("No Lexis Vault credentials configured")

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
                "User-Agent": "CourtDocumentAggregator/0.1.0"
            })
            logger.info("Successfully obtained Lexis Vault access token")
        except Exception as e:
            logger.error(f"Error obtaining Lexis Vault access token: {e}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def create_vault(self, name: str, description: Optional[str] = None) -> Optional[str]:
        """Create a new vault for storing documents.

        Args:
            name: Name of the vault
            description: Optional description

        Returns:
            Vault ID if successful, None otherwise
        """
        try:
            data = {"name": name}
            if description:
                data["description"] = description

            response = self.session.post(
                f"{self.base_url}/vault/v1/vaults",
                json=data,
                timeout=config.request_timeout
            )
            response.raise_for_status()
            result = response.json()
            vault_id = result.get("vaultId")
            logger.info(f"Created vault '{name}' with ID: {vault_id}")
            return vault_id
        except Exception as e:
            logger.error(f"Error creating vault: {e}")
            return None

    def list_vaults(self) -> List[Dict[str, Any]]:
        """List all available vaults.

        Returns:
            List of vault dictionaries
        """
        try:
            response = self.session.get(
                f"{self.base_url}/vault/v1/vaults",
                timeout=config.request_timeout
            )
            response.raise_for_status()
            result = response.json()
            return result.get("vaults", [])
        except Exception as e:
            logger.error(f"Error listing vaults: {e}")
            return []

    def get_vault(self, vault_id: str) -> Optional[Dict[str, Any]]:
        """Get details about a specific vault.

        Args:
            vault_id: Vault ID

        Returns:
            Vault details or None if not found
        """
        try:
            response = self.session.get(
                f"{self.base_url}/vault/v1/vaults/{vault_id}",
                timeout=config.request_timeout
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error getting vault {vault_id}: {e}")
            return None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def upload_document(self, vault_id: str, file_path: Path,
                       metadata: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """Upload a document to a vault.

        Args:
            vault_id: Target vault ID
            file_path: Path to the document file
            metadata: Optional metadata for the document

        Returns:
            Document ID if successful, None otherwise
        """
        try:
            with open(file_path, "rb") as f:
                files = {"file": (file_path.name, f, "application/pdf")}
                data = metadata or {}
                data["vaultId"] = vault_id

                response = self.session.post(
                    f"{self.base_url}/vault/v1/documents",
                    files=files,
                    data=data,
                    timeout=config.request_timeout * 2  # Longer timeout for uploads
                )
                response.raise_for_status()
                result = response.json()
                doc_id = result.get("documentId")
                logger.info(f"Uploaded {file_path.name} to vault {vault_id}, document ID: {doc_id}")
                return doc_id
        except Exception as e:
            logger.error(f"Error uploading document {file_path}: {e}")
            return None

    def upload_documents(self, vault_id: str, file_paths: List[Path],
                        metadata_list: Optional[List[Dict[str, Any]]] = None) -> List[Optional[str]]:
        """Upload multiple documents to a vault.

        Args:
            vault_id: Target vault ID
            file_paths: List of paths to document files
            metadata_list: Optional list of metadata dictionaries (must match file_paths length)

        Returns:
            List of document IDs (None for failed uploads)
        """
        document_ids = []
        metadata_list = metadata_list or [None] * len(file_paths)

        for file_path, metadata in zip(file_paths, metadata_list):
            doc_id = self.upload_document(vault_id, file_path, metadata)
            document_ids.append(doc_id)

        return document_ids

    def create_folder(self, vault_id: str, folder_name: str,
                     parent_folder_id: Optional[str] = None) -> Optional[str]:
        """Create a folder within a vault.

        Args:
            vault_id: Vault ID
            folder_name: Name of the folder
            parent_folder_id: Optional parent folder ID

        Returns:
            Folder ID if successful, None otherwise
        """
        try:
            data = {
                "vaultId": vault_id,
                "name": folder_name
            }
            if parent_folder_id:
                data["parentFolderId"] = parent_folder_id

            response = self.session.post(
                f"{self.base_url}/vault/v1/folders",
                json=data,
                timeout=config.request_timeout
            )
            response.raise_for_status()
            result = response.json()
            folder_id = result.get("folderId")
            logger.info(f"Created folder '{folder_name}' in vault {vault_id}")
            return folder_id
        except Exception as e:
            logger.error(f"Error creating folder: {e}")
            return None

    def organize_documents_by_case(self, vault_id: str,
                                   case_documents: Dict[str, List[Path]]) -> Dict[str, List[str]]:
        """Upload and organize documents by case into separate folders.

        Args:
            vault_id: Target vault ID
            case_documents: Dictionary mapping case IDs to lists of document paths

        Returns:
            Dictionary mapping case IDs to lists of uploaded document IDs
        """
        results = {}

        for case_id, documents in case_documents.items():
            # Create folder for this case
            folder_id = self.create_folder(vault_id, f"Case_{case_id}")

            # Upload documents to the case folder
            metadata_list = [{"folderId": folder_id, "caseId": case_id} for _ in documents]
            doc_ids = self.upload_documents(vault_id, documents, metadata_list)
            results[case_id] = doc_ids

        return results
