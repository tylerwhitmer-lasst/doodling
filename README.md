# Court Document Aggregator

A Python tool for pulling court documents from multiple sources (CourtListener, DocketAlarm, LexisNexis) and uploading them to document management and AI analysis platforms (Lexis Vault, NotebookLM).

## Features

- **Multi-source document retrieval**: Fetch court documents from:
  - CourtListener (RECAP Archive)
  - DocketAlarm
  - LexisNexis

- **Flexible storage options**: Upload documents to:
  - Lexis Vault (for legal document management)
  - Google Drive / NotebookLM (for AI-powered analysis)

- **Document processing**: Extract text and metadata from PDFs

- **Complete workflows**: Search, download, and upload in a single command

- **CLI interface**: Easy-to-use command-line interface with progress tracking

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd doodling
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure API credentials:
```bash
cp .env.example .env
```

Edit the `.env` file and add your API credentials.

## Configuration

### Required API Keys

#### CourtListener
1. Create a free account at [courtlistener.com](https://www.courtlistener.com)
2. Navigate to your profile settings
3. Generate an API key
4. Add to `.env`: `COURTLISTENER_API_KEY=your_key_here`

#### DocketAlarm
1. Sign up at [docketalarm.com](https://www.docketalarm.com)
2. Subscribe to an API plan
3. Retrieve your API key from account settings
4. Add to `.env`: `DOCKETALARM_API_KEY=your_key_here`

#### LexisNexis (Optional)
1. Contact LexisNexis for API access
2. Obtain either an API key or OAuth2 credentials
3. Add credentials to `.env`

#### Google Drive / NotebookLM (Optional)
1. Create a Google Cloud project
2. Enable the Google Drive API
3. Create a service account and download credentials JSON
4. Save the credentials file and update `.env` with the path
5. Add to `.env`: `GOOGLE_CREDENTIALS_PATH=/path/to/credentials.json`

## Usage

### Check Configuration Status

```bash
python main.py status
```

This displays which API services are properly configured.

### Search for Court Documents

#### Search only (no download):
```bash
python main.py search cases "Apple Inc v. Samsung"
```

#### Search and download:
```bash
python main.py search cases "Apple Inc v. Samsung" --download
```

#### Specify source:
```bash
python main.py search cases "Apple Inc v. Samsung" --source docketalarm --download
```

#### Limit results:
```bash
python main.py search cases "patent infringement" --limit 20 --download
```

### Upload Documents

#### Upload to NotebookLM (Google Drive):
```bash
python main.py upload notebooklm --collection-name "Apple v Samsung Case"
```

#### Upload from specific directory:
```bash
python main.py upload notebooklm --directory ./my-documents --collection-name "My Cases"
```

#### Share with someone:
```bash
python main.py upload notebooklm --share-with lawyer@example.com
```

#### Upload to Lexis Vault:
```bash
python main.py upload lexis-vault --vault-name "Apple v Samsung"
```

#### Use existing vault:
```bash
python main.py upload lexis-vault --vault-id abc123
```

### Complete Workflows

Run a complete workflow that searches, downloads, and uploads in one command:

```bash
python main.py workflow search-and-upload "Apple Inc v. Samsung"
```

#### Workflow options:
```bash
# Use different source
python main.py workflow search-and-upload "patent case" --source docketalarm

# Upload to different destination
python main.py workflow search-and-upload "trademark dispute" --destination lexis-vault

# Upload to both platforms
python main.py workflow search-and-upload "copyright case" --destination both

# Limit number of cases
python main.py workflow search-and-upload "securities fraud" --limit 10

# Custom collection name
python main.py workflow search-and-upload "securities fraud" --collection-name "SEC Cases 2024"
```

### Process Documents

Analyze downloaded PDFs and extract metadata:

```bash
python main.py process
```

Or process a specific directory:
```bash
python main.py process --directory ./documents
```

## Project Structure

```
doodling/
├── court_aggregator/
│   ├── api/                    # API integration modules
│   │   ├── courtlistener.py   # CourtListener API client
│   │   ├── docketalarm.py     # DocketAlarm API client
│   │   └── lexis.py           # LexisNexis API client
│   ├── storage/                # Storage platform integrations
│   │   ├── lexis_vault.py     # Lexis Vault uploader
│   │   └── notebooklm.py      # NotebookLM/Google Drive uploader
│   ├── utils/                  # Utility modules
│   │   ├── config.py          # Configuration management
│   │   └── document_processor.py  # PDF processing utilities
│   └── cli.py                  # Command-line interface
├── downloads/                  # Default download directory
├── .env                        # API credentials (create from .env.example)
├── .env.example               # Example environment configuration
├── requirements.txt           # Python dependencies
├── main.py                    # Entry point
└── README.md                  # This file
```

## Use Cases

### 1. Legal Research with AI Analysis

```bash
# Search and upload to NotebookLM for AI-powered analysis
python main.py workflow search-and-upload "employment discrimination" \
  --destination notebooklm \
  --limit 10
```

Then open NotebookLM and create insights from the uploaded documents.

### 2. Case File Management

```bash
# Download case documents and organize in Lexis Vault
python main.py workflow search-and-upload "Smith v. Jones" \
  --source courtlistener \
  --destination lexis-vault
```

### 3. Comparative Analysis

```bash
# Download from multiple sources for comprehensive research
python main.py search cases "patent troll" --source courtlistener --download
python main.py search cases "patent troll" --source docketalarm --download

# Upload everything for analysis
python main.py upload notebooklm --collection-name "Patent Troll Research"
```

### 4. Document Processing Pipeline

```bash
# Download documents
python main.py search cases "antitrust" --download --limit 5

# Process and analyze
python main.py process

# Upload to both platforms
python main.py upload notebooklm --collection-name "Antitrust Cases"
python main.py upload lexis-vault --vault-name "Antitrust Research"
```

## API Rate Limits

Be aware of API rate limits:

- **CourtListener**: Check their [API documentation](https://www.courtlistener.com/help/api/)
- **DocketAlarm**: Varies by subscription plan
- **LexisNexis**: Contact your account representative
- **Google Drive API**: 1,000 requests per 100 seconds per user

The tool includes automatic retry logic with exponential backoff for handling rate limits.

## Troubleshooting

### "No API credentials configured"
- Ensure you've copied `.env.example` to `.env` and filled in your credentials
- Check that the `.env` file is in the project root directory

### "Failed to download document"
- Some documents may require authentication or have access restrictions
- Check your API subscription level and permissions
- Verify the document URL is still valid

### "Google Drive authentication failed"
- Ensure your service account credentials file exists at the specified path
- Verify the service account has the necessary API permissions enabled
- Check that the Google Drive API is enabled in your Google Cloud project

### "Upload failed"
- Check network connectivity
- Verify you have sufficient storage quota
- Ensure file formats are supported (primarily PDF)

## Development

### Adding New API Sources

To add a new court document source:

1. Create a new client in `court_aggregator/api/`
2. Implement methods: `search_cases()`, `get_case_documents()`, `download_document()`
3. Add configuration options in `utils/config.py`
4. Update CLI commands in `cli.py`

### Adding New Storage Platforms

To add a new upload destination:

1. Create a new client in `court_aggregator/storage/`
2. Implement methods: `create_collection()`, `upload_document()`, `upload_documents()`
3. Add configuration in `utils/config.py`
4. Update CLI upload commands in `cli.py`

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is provided as-is for educational and research purposes.

## Disclaimer

This tool is designed for legitimate legal research and case management purposes. Users are responsible for:

- Complying with all applicable terms of service for API providers
- Respecting copyright and intellectual property rights
- Following proper authorization procedures when accessing court documents
- Adhering to applicable laws and regulations regarding legal document handling

Always verify that you have proper authorization to access and use court documents.

## Support

For issues, questions, or feature requests, please open an issue on the repository.

## Acknowledgments

- CourtListener / Free Law Project for providing public access to court documents
- DocketAlarm for their comprehensive docket tracking service
- Google for NotebookLM and associated APIs
