"""Command-line interface for the Court Document Aggregator."""

import click
import logging
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.progress import track

from .api.courtlistener import CourtListenerClient
from .api.docketalarm import DocketAlarmClient
from .api.lexis import LexisClient
from .storage.lexis_vault import LexisVaultClient
from .storage.notebooklm import NotebookLMClient
from .utils.config import config
from .utils.document_processor import DocumentProcessor

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Rich console for pretty output
console = Console()


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """Court Document Aggregator - Pull and analyze court documents."""
    pass


@cli.command()
def status():
    """Check the status of API configurations."""
    console.print("\n[bold]API Configuration Status[/bold]\n")

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Service", style="cyan")
    table.add_column("Status", style="green")

    services = [
        ("CourtListener", config.validate_courtlistener()),
        ("DocketAlarm", config.validate_docketalarm()),
        ("Lexis/Lexis Vault", config.validate_lexis()),
        ("NotebookLM (Google Drive)", config.validate_notebooklm()),
    ]

    for service, status in services:
        status_text = "✓ Configured" if status else "✗ Not Configured"
        style = "green" if status else "red"
        table.add_row(service, f"[{style}]{status_text}[/{style}]")

    console.print(table)
    console.print(f"\nDownloads directory: {config.downloads_dir}\n")


@cli.group()
def search():
    """Search for court documents."""
    pass


@search.command()
@click.argument('query')
@click.option('--source', type=click.Choice(['courtlistener', 'docketalarm', 'lexis']),
              default='courtlistener', help='Document source')
@click.option('--limit', default=10, help='Maximum number of results')
@click.option('--download/--no-download', default=False, help='Download documents')
def cases(query, source, limit, download):
    """Search for cases by query."""
    console.print(f"\n[bold]Searching {source} for:[/bold] {query}\n")

    download_dir = config.downloads_dir if download else None

    if source == 'courtlistener':
        client = CourtListenerClient()
        dockets = client.search_dockets(query, limit=limit)

        if not dockets:
            console.print("[yellow]No results found.[/yellow]")
            return

        for docket in dockets:
            console.print(f"[cyan]{docket.get('case_name', 'Unknown')}[/cyan]")
            console.print(f"  ID: {docket.get('id')}")
            console.print(f"  Court: {docket.get('court', 'Unknown')}")
            console.print(f"  Date Filed: {docket.get('date_filed', 'Unknown')}\n")

        if download:
            console.print("\n[bold]Downloading documents...[/bold]\n")
            for docket in track(dockets, description="Processing cases..."):
                docket_id = docket.get('id')
                if docket_id:
                    client.get_case_documents(docket_id, download_dir)

    elif source == 'docketalarm':
        client = DocketAlarmClient()
        cases_list = client.search_cases(query, limit=limit)

        if not cases_list:
            console.print("[yellow]No results found.[/yellow]")
            return

        for case in cases_list:
            console.print(f"[cyan]{case.get('title', 'Unknown')}[/cyan]")
            console.print(f"  ID: {case.get('id')}")
            console.print(f"  Court: {case.get('court', 'Unknown')}\n")

        if download:
            console.print("\n[bold]Downloading documents...[/bold]\n")
            for case in track(cases_list, description="Processing cases..."):
                case_id = case.get('id')
                if case_id:
                    client.get_case_documents(case_id, download_dir)

    elif source == 'lexis':
        client = LexisClient()
        cases_list = client.search_cases(query, limit=limit)

        if not cases_list:
            console.print("[yellow]No results found.[/yellow]")
            return

        for case in cases_list:
            console.print(f"[cyan]{case.get('title', 'Unknown')}[/cyan]")
            console.print(f"  Document ID: {case.get('documentId')}\n")

        if download:
            console.print("\n[bold]Downloading documents...[/bold]\n")
            client.search_and_download(query, download_dir, max_documents=limit)

    console.print(f"\n[green]Search complete![/green]")
    if download:
        console.print(f"Documents saved to: {config.downloads_dir}\n")


@cli.group()
def upload():
    """Upload documents to storage platforms."""
    pass


@upload.command()
@click.option('--vault-id', help='Existing vault ID (or create new)')
@click.option('--vault-name', default='Court Documents', help='Name for new vault')
@click.option('--directory', type=click.Path(exists=True), help='Directory to upload from')
def lexis_vault(vault_id, vault_name, directory):
    """Upload documents to Lexis Vault."""
    client = LexisVaultClient()

    if not vault_id:
        console.print(f"\n[bold]Creating new vault:[/bold] {vault_name}\n")
        vault_id = client.create_vault(vault_name, "Court documents collection")
        if not vault_id:
            console.print("[red]Failed to create vault.[/red]")
            return
    else:
        console.print(f"\n[bold]Using vault ID:[/bold] {vault_id}\n")

    upload_dir = Path(directory) if directory else config.downloads_dir

    # Get all PDF files
    pdf_files = list(upload_dir.glob("*.pdf"))

    if not pdf_files:
        console.print(f"[yellow]No PDF files found in {upload_dir}[/yellow]")
        return

    console.print(f"[bold]Uploading {len(pdf_files)} documents...[/bold]\n")

    for pdf_file in track(pdf_files, description="Uploading..."):
        client.upload_document(vault_id, pdf_file)

    console.print(f"\n[green]Upload complete![/green]")
    console.print(f"Vault ID: {vault_id}\n")


@upload.command()
@click.option('--collection-name', default='Court Documents', help='Name for the collection')
@click.option('--directory', type=click.Path(exists=True), help='Directory to upload from')
@click.option('--share-with', help='Email address to share the folder with')
def notebooklm(collection_name, directory, share_with):
    """Upload documents to Google Drive for NotebookLM."""
    client = NotebookLMClient()

    upload_dir = Path(directory) if directory else config.downloads_dir

    # Get all document files
    doc_files = list(upload_dir.glob("*.pdf")) + list(upload_dir.glob("*.docx"))

    if not doc_files:
        console.print(f"[yellow]No documents found in {upload_dir}[/yellow]")
        return

    console.print(f"\n[bold]Creating NotebookLM collection:[/bold] {collection_name}\n")
    console.print(f"[bold]Uploading {len(doc_files)} documents...[/bold]\n")

    result = client.create_notebooklm_collection(collection_name, doc_files)

    if not result:
        console.print("[red]Failed to create collection.[/red]")
        return

    console.print(f"\n[green]Upload complete![/green]")
    console.print(f"Uploaded: {result['num_files']}/{result['total_files']} files")
    console.print(f"Folder ID: {result['folder_id']}")

    # Get folder link
    folder_link = client.get_folder_link(result['folder_id'])
    if folder_link:
        console.print(f"Folder link: {folder_link}")

    # Share if requested
    if share_with:
        if client.share_folder(result['folder_id'], share_with):
            console.print(f"\n[green]Folder shared with {share_with}[/green]")

    console.print("\n[bold cyan]Next steps:[/bold cyan]")
    console.print("1. Open NotebookLM (notebooklm.google.com)")
    console.print("2. Create a new notebook")
    console.print("3. Add sources from the uploaded Google Drive folder\n")


@cli.group()
def workflow():
    """Run complete workflows."""
    pass


@workflow.command()
@click.argument('query')
@click.option('--source', type=click.Choice(['courtlistener', 'docketalarm', 'lexis']),
              default='courtlistener', help='Document source')
@click.option('--destination', type=click.Choice(['lexis-vault', 'notebooklm', 'both']),
              default='notebooklm', help='Upload destination')
@click.option('--limit', default=5, help='Maximum number of cases')
@click.option('--collection-name', help='Name for collection (default: query)')
def search_and_upload(query, source, destination, limit, collection_name):
    """Complete workflow: search, download, and upload documents."""
    collection_name = collection_name or query

    # Step 1: Search and download
    console.print(f"\n[bold]Step 1: Searching and downloading from {source}[/bold]\n")

    if source == 'courtlistener':
        client = CourtListenerClient()
        results = client.search_and_download(query, config.downloads_dir, max_cases=limit)
    elif source == 'docketalarm':
        client = DocketAlarmClient()
        results = client.search_and_download(query, config.downloads_dir, max_cases=limit)
    else:  # lexis
        client = LexisClient()
        client.search_and_download(query, config.downloads_dir, max_documents=limit)
        results = {}

    total_files = sum(len(files) for files in results.values()) if results else len(list(config.downloads_dir.glob("*.pdf")))
    console.print(f"\n[green]Downloaded {total_files} documents[/green]\n")

    if total_files == 0:
        console.print("[yellow]No documents to upload.[/yellow]")
        return

    # Step 2: Upload
    if destination in ['notebooklm', 'both']:
        console.print(f"\n[bold]Step 2: Uploading to NotebookLM[/bold]\n")
        nlm_client = NotebookLMClient()
        doc_files = list(config.downloads_dir.glob("*.pdf"))
        nlm_result = nlm_client.create_notebooklm_collection(collection_name, doc_files)

        if nlm_result:
            console.print(f"[green]✓ NotebookLM: {nlm_result['num_files']} files uploaded[/green]")
            folder_link = nlm_client.get_folder_link(nlm_result['folder_id'])
            if folder_link:
                console.print(f"  Link: {folder_link}")

    if destination in ['lexis-vault', 'both']:
        console.print(f"\n[bold]Step 2: Uploading to Lexis Vault[/bold]\n")
        vault_client = LexisVaultClient()
        vault_id = vault_client.create_vault(collection_name)

        if vault_id:
            pdf_files = list(config.downloads_dir.glob("*.pdf"))
            vault_client.upload_documents(vault_id, pdf_files)
            console.print(f"[green]✓ Lexis Vault: Documents uploaded to vault {vault_id}[/green]")

    console.print("\n[bold green]Workflow complete![/bold green]\n")


@cli.command()
@click.option('--directory', type=click.Path(exists=True), help='Directory to process')
def process(directory):
    """Process and analyze downloaded documents."""
    process_dir = Path(directory) if directory else config.downloads_dir

    console.print(f"\n[bold]Processing documents in:[/bold] {process_dir}\n")

    results = DocumentProcessor.process_directory(process_dir)

    if not results:
        console.print("[yellow]No PDF files found.[/yellow]")
        return

    for filename, data in results.items():
        console.print(f"\n[cyan]{filename}[/cyan]")
        console.print(f"  Pages: {data.get('num_pages', 'Unknown')}")
        console.print(f"  Size: {data.get('size_bytes', 0) / 1024:.1f} KB")
        if data.get('title'):
            console.print(f"  Title: {data['title']}")

    console.print(f"\n[green]Processed {len(results)} documents[/green]\n")


if __name__ == '__main__':
    cli()
