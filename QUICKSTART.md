# Quick Start Guide

Get started with Court Document Aggregator in 5 minutes.

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd doodling

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Minimal Setup (Free Tier)

To get started quickly with free services:

### 1. CourtListener (Free)

```bash
# Copy environment template
cp .env.example .env

# Get free API key:
# 1. Visit https://www.courtlistener.com/sign-up/
# 2. Create account
# 3. Go to Profile → API
# 4. Copy your API key

# Edit .env and add:
# COURTLISTENER_API_KEY=your_key_here
```

### 2. Test Your Setup

```bash
# Check status
python main.py status

# Should show CourtListener as ✓ Configured
```

### 3. Search for Documents

```bash
# Search without downloading
python main.py search cases "Apple Inc"

# Search and download
python main.py search cases "Apple Inc" --download --limit 3
```

## Using NotebookLM (Free with Google Account)

### 1. Set Up Google Drive API

```bash
# 1. Go to https://console.cloud.google.com
# 2. Create a new project
# 3. Enable "Google Drive API"
# 4. Create Service Account:
#    - Go to IAM & Admin → Service Accounts
#    - Create Service Account
#    - Download JSON key file
# 5. Save JSON file to project directory

# Edit .env:
# GOOGLE_CREDENTIALS_PATH=/full/path/to/your/credentials.json
```

### 2. Upload to NotebookLM

```bash
# Upload downloaded documents
python main.py upload notebooklm --collection-name "My First Case"

# Complete workflow
python main.py workflow search-and-upload "securities fraud" \
  --destination notebooklm \
  --limit 5
```

### 3. Analyze in NotebookLM

```bash
# After upload, you'll get a Google Drive link
# 1. Open https://notebooklm.google.com
# 2. Create new notebook
# 3. Add sources from your Google Drive folder
# 4. Ask questions about the documents!
```

## Common Workflows

### Legal Research

```bash
# Find cases on a topic
python main.py search cases "employment discrimination" --limit 10 --download

# Upload for AI analysis
python main.py upload notebooklm --collection-name "Employment Law Research"
```

### Case Preparation

```bash
# Complete workflow: search → download → upload
python main.py workflow search-and-upload "Smith v. Jones" \
  --source courtlistener \
  --destination notebooklm
```

### Document Analysis

```bash
# Download documents
python main.py search cases "patent litigation" --download --limit 5

# Analyze PDFs
python main.py process
```

## Next Steps

1. **Add More Sources**: Get API keys for DocketAlarm or LexisNexis
2. **Automate Workflows**: Create shell scripts for repeated searches
3. **Customize**: Modify the code to fit your specific needs

## Troubleshooting

**"No results found"**
- Try broader search terms
- Check different sources with `--source` option

**"Google Drive authentication failed"**
- Ensure credentials.json path is correct in .env
- Verify Google Drive API is enabled in Cloud Console

**"API rate limit exceeded"**
- Wait a few minutes and try again
- Reduce --limit parameter
- Check your API plan limits

## Tips

- Start with small `--limit` values (3-5) to test
- Use specific case names or docket numbers for precise results
- NotebookLM works best with 10-50 documents per collection
- Check `downloads/` folder to see what was downloaded

## Example Session

```bash
# 1. Check setup
python main.py status

# 2. Quick search
python main.py search cases "Tesla" --limit 3

# 3. Download some documents
python main.py search cases "Tesla" --download --limit 3

# 4. Upload to NotebookLM
python main.py upload notebooklm --collection-name "Tesla Cases"

# 5. Open the Google Drive link in NotebookLM and start asking questions!
```

## Need Help?

- Check the full README.md for detailed documentation
- Open an issue on GitHub
- Review the example .env.example file for configuration options
