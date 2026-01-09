"""NotebookLM integration for uploading documents for AI analysis."""

import logging
from pathlib import Path
from typing import List, Dict, Optional, Any
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

from ..utils.config import config

logger = logging.getLogger(__name__)


class NotebookLMClient:
    """Client for uploading documents to Google Drive for NotebookLM analysis."""

    # NotebookLM scopes
    SCOPES = [
        'https://www.googleapis.com/auth/drive.file',
        'https://www.googleapis.com/auth/documents'
    ]

    def __init__(self, credentials_path: Optional[str] = None):
        """Initialize NotebookLM client.

        Args:
            credentials_path: Path to Google Cloud service account credentials JSON
        """
        self.credentials_path = credentials_path or config.google_credentials_path
        self.service = None

        if self.credentials_path and Path(self.credentials_path).exists():
            self._authenticate()
        else:
            logger.warning("No Google credentials configured for NotebookLM")

    def _authenticate(self):
        """Authenticate with Google Drive API using service account."""
        try:
            credentials = service_account.Credentials.from_service_account_file(
                self.credentials_path,
                scopes=self.SCOPES
            )
            self.service = build('drive', 'v3', credentials=credentials)
            logger.info("Successfully authenticated with Google Drive API")
        except Exception as e:
            logger.error(f"Error authenticating with Google Drive: {e}")

    def create_folder(self, folder_name: str,
                     parent_folder_id: Optional[str] = None) -> Optional[str]:
        """Create a folder in Google Drive.

        Args:
            folder_name: Name of the folder
            parent_folder_id: Optional parent folder ID

        Returns:
            Folder ID if successful, None otherwise
        """
        if not self.service:
            logger.error("Google Drive service not initialized")
            return None

        try:
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder'
            }

            if parent_folder_id:
                file_metadata['parents'] = [parent_folder_id]

            folder = self.service.files().create(
                body=file_metadata,
                fields='id, name, webViewLink'
            ).execute()

            folder_id = folder.get('id')
            logger.info(f"Created folder '{folder_name}' with ID: {folder_id}")
            logger.info(f"Folder link: {folder.get('webViewLink')}")
            return folder_id
        except HttpError as e:
            logger.error(f"Error creating folder: {e}")
            return None

    def upload_document(self, file_path: Path, folder_id: Optional[str] = None,
                       description: Optional[str] = None) -> Optional[str]:
        """Upload a document to Google Drive.

        Args:
            file_path: Path to the document file
            folder_id: Optional folder ID to upload to
            description: Optional description for the file

        Returns:
            File ID if successful, None otherwise
        """
        if not self.service:
            logger.error("Google Drive service not initialized")
            return None

        try:
            # Determine MIME type based on file extension
            mime_types = {
                '.pdf': 'application/pdf',
                '.doc': 'application/msword',
                '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                '.txt': 'text/plain'
            }
            mime_type = mime_types.get(file_path.suffix.lower(), 'application/octet-stream')

            file_metadata = {'name': file_path.name}

            if folder_id:
                file_metadata['parents'] = [folder_id]

            if description:
                file_metadata['description'] = description

            media = MediaFileUpload(
                str(file_path),
                mimetype=mime_type,
                resumable=True
            )

            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, name, webViewLink'
            ).execute()

            file_id = file.get('id')
            logger.info(f"Uploaded {file_path.name} with ID: {file_id}")
            logger.info(f"File link: {file.get('webViewLink')}")
            return file_id
        except HttpError as e:
            logger.error(f"Error uploading document {file_path}: {e}")
            return None

    def upload_documents(self, file_paths: List[Path],
                        folder_id: Optional[str] = None) -> List[Optional[str]]:
        """Upload multiple documents to Google Drive.

        Args:
            file_paths: List of paths to document files
            folder_id: Optional folder ID to upload to

        Returns:
            List of file IDs (None for failed uploads)
        """
        file_ids = []

        for file_path in file_paths:
            file_id = self.upload_document(file_path, folder_id)
            file_ids.append(file_id)

        return file_ids

    def create_notebooklm_collection(self, collection_name: str,
                                    documents: List[Path]) -> Optional[Dict[str, Any]]:
        """Create a NotebookLM collection by uploading documents to a dedicated folder.

        Args:
            collection_name: Name for the collection/folder
            documents: List of document paths to include

        Returns:
            Dictionary with folder info and uploaded file IDs
        """
        # Create a folder for this collection
        folder_id = self.create_folder(collection_name)

        if not folder_id:
            return None

        # Upload all documents to the folder
        file_ids = self.upload_documents(documents, folder_id)

        result = {
            'folder_id': folder_id,
            'folder_name': collection_name,
            'file_ids': file_ids,
            'num_files': len([f for f in file_ids if f is not None]),
            'total_files': len(documents)
        }

        logger.info(
            f"Created NotebookLM collection '{collection_name}': "
            f"{result['num_files']}/{result['total_files']} files uploaded"
        )

        return result

    def organize_by_case(self, case_documents: Dict[str, List[Path]],
                        parent_folder_name: str = "Court Cases") -> Dict[str, Dict[str, Any]]:
        """Upload and organize documents by case into separate folders.

        Args:
            case_documents: Dictionary mapping case IDs to lists of document paths
            parent_folder_name: Name for the parent folder

        Returns:
            Dictionary mapping case IDs to folder/upload info
        """
        # Create parent folder
        parent_folder_id = self.create_folder(parent_folder_name)

        if not parent_folder_id:
            return {}

        results = {}

        for case_id, documents in case_documents.items():
            # Create subfolder for this case
            case_folder_id = self.create_folder(
                f"Case_{case_id}",
                parent_folder_id
            )

            if not case_folder_id:
                continue

            # Upload documents to the case folder
            file_ids = self.upload_documents(documents, case_folder_id)

            results[case_id] = {
                'folder_id': case_folder_id,
                'file_ids': file_ids,
                'num_files': len([f for f in file_ids if f is not None]),
                'total_files': len(documents)
            }

        return results

    def get_folder_link(self, folder_id: str) -> Optional[str]:
        """Get the web view link for a folder.

        Args:
            folder_id: Google Drive folder ID

        Returns:
            Web view link or None if error
        """
        if not self.service:
            logger.error("Google Drive service not initialized")
            return None

        try:
            folder = self.service.files().get(
                fileId=folder_id,
                fields='webViewLink'
            ).execute()
            return folder.get('webViewLink')
        except HttpError as e:
            logger.error(f"Error getting folder link: {e}")
            return None

    def share_folder(self, folder_id: str, email: str,
                    role: str = 'reader') -> bool:
        """Share a folder with a specific email address.

        Args:
            folder_id: Google Drive folder ID
            email: Email address to share with
            role: Permission role (reader, writer, commenter, owner)

        Returns:
            True if successful, False otherwise
        """
        if not self.service:
            logger.error("Google Drive service not initialized")
            return False

        try:
            permission = {
                'type': 'user',
                'role': role,
                'emailAddress': email
            }

            self.service.permissions().create(
                fileId=folder_id,
                body=permission,
                sendNotificationEmail=True
            ).execute()

            logger.info(f"Shared folder {folder_id} with {email} as {role}")
            return True
        except HttpError as e:
            logger.error(f"Error sharing folder: {e}")
            return False
