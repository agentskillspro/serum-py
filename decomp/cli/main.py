"""
Comprehensive CLI for Decomp - Domain-Specific LLM Fingerprinting Framework.
"""
import asyncio
import click
import json
import os
from pathlib import Path
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from ..config.settings import Config, DatasetConfig
from ..dataset.generator import DatasetGenerator
from ..core.fingerprint import Fingerprinter
from ..fingerprint.domain_fingerprint import DomainFingerprintManager
from ..fingerprint.cross_model_tester import CrossModelTester
from ..workspace.manager import WorkspaceManager
from ..embeddings.base import EmbedderType, get_embedder
from ..utils.cost_estimator import CostEstimator, collect_documents, format_cost_estimate
from ..utils.sampler import SamplingStrategy, ChunkSampler
from .registry import registry as registry_group

console = Console()


def run_async(coro):
    """Helper to run async functions."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@click.group()
@click.version_option(version="0.2.0", prog_name="decomp")
def cli():
    """
    Decomp - Domain-Specific LLM Fingerprinting Framework

    Generate fingerprints from domain documents and test model compatibility.
    Supports any model through litellm (OpenAI, Anthropic, Ollama, etc.)
    """
    pass


# =============================================================================
# Fingerprint Management Commands
# =============================================================================

@cli.group()
def fingerprint():
    """Manage domain fingerprints."""
    pass


@fingerprint.command("create")
@click.option("--name", required=True, help="Name for the domain fingerprint")
@click.option("--domain-type", default="general",
              type=click.Choice(["general", "legal", "medical", "technical", "financial"]),
              help="Type of domain")
@click.option("--documents", "-d", required=True, multiple=True,
              help="Path to documents or folders (can specify multiple)")
@click.option("--model", required=True, help="Model for generation (e.g., openai/gpt-4)")
@click.option("--output", "-o", default="./fingerprints", help="Output directory")
@click.option("--version", default="1.0.0", help="Initial version")
@click.option("--chunk-size", default=1000, help="Chunk size for document processing")
@click.option("--overlap", default=100, help="Overlap between chunks")
@click.option("--embedder", default="sentence-transformers",
              type=click.Choice(["sentence-transformers", "litellm"]),
              help="Embedder type (sentence-transformers is free/local)")
@click.option("--embedder-model", default=None,
              help="Embedder model (default: all-MiniLM-L6-v2 for ST)")
@click.option("--sample-strategy", default="cluster",
              type=click.Choice(["full", "random", "cluster"]),
              help="Sampling strategy for chunks")
@click.option("--sample-size", default=100, help="Max chunks to process (0 for all)")
@click.option("--yes", "-y", is_flag=True, help="Skip cost confirmation")
def create_fingerprint(name, domain_type, documents, model, output, version,
                       chunk_size, overlap, embedder, embedder_model,
                       sample_strategy, sample_size, yes):
    """Create a new domain fingerprint from documents."""

    # Collect all documents (supports folders)
    doc_paths = collect_documents(list(documents))

    if not doc_paths:
        console.print("[red]Error: No valid documents found[/red]")
        return

    console.print(Panel.fit(
        f"[bold blue]Creating Domain Fingerprint[/bold blue]\n"
        f"Name: {name}\n"
        f"Domain: {domain_type}\n"
        f"Documents: {len(doc_paths)}\n"
        f"Embedder: {embedder}",
        title="Decomp"
    ))

    # Show documents found
    if len(doc_paths) <= 10:
        for doc in doc_paths:
            console.print(f"  • {doc.name}")
    else:
        for doc in doc_paths[:5]:
            console.print(f"  • {doc.name}")
        console.print(f"  ... and {len(doc_paths) - 5} more")

    # Load documents and estimate chunks
    all_text = ""
    for doc_path in doc_paths:
        try:
            with open(doc_path, 'r', encoding='utf-8') as f:
                all_text += f.read() + "\n"
        except Exception as e:
            console.print(f"[yellow]Warning: Could not read {doc_path}: {e}[/yellow]")

    # Rough chunk estimate
    estimated_chunks = max(1, len(all_text) // (chunk_size - overlap))

    if sample_size > 0 and estimated_chunks > sample_size:
        effective_chunks = sample_size
    else:
        effective_chunks = estimated_chunks

    # Cost estimation
    estimator = CostEstimator(model)

    # Create dummy chunks for estimation
    dummy_chunks = ["x" * chunk_size] * effective_chunks
    estimate = estimator.estimate_fingerprint_cost(
        chunks=dummy_chunks,
        instruction_types=4,
        embedder_type=embedder,
        embedding_model=embedder_model if embedder == "litellm" else None
    )
    estimate["chunks"] = effective_chunks

    # Display cost estimate
    console.print("\n[bold]Cost Estimation:[/bold]")
    console.print(Panel(format_cost_estimate(estimate), title="Estimated Cost"))

    # Confirm
    if not yes:
        if not click.confirm("\nProceed with fingerprint creation?"):
            console.print("[yellow]Aborted.[/yellow]")
            return

    manager = DomainFingerprintManager(output)

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Creating fingerprint...", total=None)
        try:
            fingerprint_id = run_async(manager.create_domain_fingerprint(
                domain_name=name,
                domain_type=domain_type,
                document_paths=[str(p) for p in doc_paths],
                generator_config={
                    "model": model,
                    "api_key": os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY"),
                    "chunk_size": chunk_size,
                    "overlap": overlap,
                    "embedder_type": embedder,
                    "embedder_model": embedder_model,
                    "sample_strategy": sample_strategy,
                    "sample_size": sample_size
                },
                baseline_models=[{"model": model, "api_key": os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY")}],
                initial_version=version
            ))
            progress.update(task, completed=True)
            console.print(f"\n[green]✓ Fingerprint created: {fingerprint_id}[/green]")
            console.print(f"  Location: {output}/{fingerprint_id}")
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]")


@fingerprint.command("list")
@click.option("--path", default="./fingerprints", help="Fingerprints directory")
def list_fingerprints(path):
    """List all available fingerprints."""
    manager = DomainFingerprintManager(path)
    fingerprints = run_async(manager.list_fingerprints())

    if not fingerprints:
        console.print("[yellow]No fingerprints found.[/yellow]")
        return

    table = Table(title="Domain Fingerprints")
    table.add_column("ID", style="cyan")
    table.add_column("Domain", style="magenta")
    table.add_column("Type", style="green")
    table.add_column("Version", style="yellow")
    table.add_column("Documents", justify="right")

    for fp in fingerprints:
        table.add_row(fp["fingerprint_id"], fp["domain_name"], fp["domain_type"],
                      fp["current_version"], str(fp["document_count"]))
    console.print(table)


@fingerprint.command("info")
@click.argument("fingerprint_id")
@click.option("--path", default="./fingerprints", help="Fingerprints directory")
def fingerprint_info(fingerprint_id, path):
    """Show detailed information about a fingerprint."""
    manager = DomainFingerprintManager(path)
    try:
        info = run_async(manager.get_fingerprint_info(fingerprint_id))
        console.print(Panel.fit(
            f"[bold]{info['domain_name']}[/bold] ({info['domain_type']})\n\n"
            f"ID: {info['fingerprint_id']}\n"
            f"Version: {info['current_version']}\n"
            f"Documents: {info['document_count']}\n"
            f"Baselines: {', '.join(info['baseline_models'])}\n"
            f"Keywords: {', '.join(info['domain_keywords'][:5])}",
            title="Fingerprint Details"
        ))
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


# =============================================================================
# Dataset Commands
# =============================================================================

@cli.group()
def dataset():
    """Generate and manage instruction datasets."""
    pass


@dataset.command("generate")
@click.option("--document", "-d", required=True, help="Path to source document")
@click.option("--name", required=True, help="Name for the dataset")
@click.option("--workspace", "-w", required=True, help="Workspace directory")
@click.option("--model", default="openai/gpt-4", help="Model for generation")
@click.option("--domain-type", default="general",
              type=click.Choice(["general", "legal", "medical", "technical", "financial"]))
@click.option("--chunk-size", default=1000, help="Chunk size")
@click.option("--overlap", default=100, help="Overlap between chunks")
def generate_dataset(document, name, workspace, model, domain_type, chunk_size, overlap):
    """Generate instruction dataset from a document."""
    console.print(Panel.fit(f"[bold blue]Generating Dataset[/bold blue]\nDocument: {document}\nModel: {model}", title="Decomp"))

    if not Path(document).exists():
        console.print(f"[red]Error: Document not found[/red]")
        return

    config = DatasetConfig(model=model, api_key=os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY"),
                           chunk_size=chunk_size, overlap=overlap)
    generator = DatasetGenerator(config, workspace)

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Generating dataset...", total=None)
        try:
            dataset_name = run_async(generator.create_dataset(document, name, domain_type=domain_type))
            progress.update(task, completed=True)
            console.print(f"\n[green]✓ Dataset generated: {dataset_name}[/green]")
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]")


@dataset.command("list")
@click.option("--workspace", "-w", required=True, help="Workspace directory")
def list_datasets(workspace):
    """List datasets in a workspace."""
    ws = WorkspaceManager(workspace)
    datasets = ws.list_datasets()

    if not datasets:
        console.print("[yellow]No datasets found.[/yellow]")
        return

    table = Table(title="Datasets")
    table.add_column("Name", style="cyan")
    table.add_column("Instructions", justify="right")
    table.add_column("Model", style="green")

    for ds in datasets:
        table.add_row(ds.get("name", "?"), str(ds.get("instruction_count", 0)), ds.get("generated_by", "?"))
    console.print(table)


# =============================================================================
# Testing Commands
# =============================================================================

@cli.group()
def test():
    """Run compatibility tests."""
    pass


@test.command("run")
@click.option("--workspace", "-w", required=True, help="Workspace with datasets")
@click.option("--dataset", "-d", required=True, help="Dataset name to test")
@click.option("--model", required=True, help="Model to test (e.g., openai/gpt-4)")
@click.option("--mode", default="both", type=click.Choice(["strict", "fuzzy", "both"]))
@click.option("--judge-model", help="Model for LLM-as-judge")
@click.option("--output", "-o", help="Output file for results (JSON)")
def run_test(workspace, dataset, model, mode, judge_model, output):
    """Run compatibility test on a dataset."""
    console.print(Panel.fit(f"[bold blue]Running Test[/bold blue]\nModel: {model}\nDataset: {dataset}\nMode: {mode}", title="Decomp"))

    config = Config(model=model, api_key=os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY"), judge_model=judge_model)
    fingerprinter = Fingerprinter(config, workspace)
    results = {}

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        try:
            if mode in ["strict", "both"]:
                task = progress.add_task("Running strict mode...", total=None)
                results["strict"] = run_async(fingerprinter.strict_mode(dataset))
                progress.update(task, completed=True)

            if mode in ["fuzzy", "both"]:
                task = progress.add_task("Running fuzzy mode...", total=None)
                results["fuzzy"] = run_async(fingerprinter.fuzzy_mode(dataset))
                progress.update(task, completed=True)
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]")
            return

    # Display results
    console.print("\n[bold]Results:[/bold]")

    if "strict" in results:
        strict = results["strict"]["drift_report"]["summary"]
        ep = results["strict"]["drift_report"].get("error_patterns", {})
        console.print(f"\n[cyan]Strict Mode:[/cyan]")
        console.print(f"  Accuracy: {strict.get('accuracy', 0):.2%}")
        console.print(f"  [yellow]Error Patterns:[/yellow]")
        console.print(f"    Terminology Drift: {ep.get('terminology_drift', {}).get('count', 0)}")
        console.print(f"    Verbosity Variance: {ep.get('verbosity_variance', {}).get('count', 0)}")
        console.print(f"    Format Deviation: {ep.get('format_deviation', {}).get('count', 0)}")

    if "fuzzy" in results:
        fuzzy = results["fuzzy"]["drift_report"]
        console.print(f"\n[cyan]Fuzzy Mode:[/cyan]")
        console.print(f"  Avg Similarity: {fuzzy.get('average_similarity', 0):.2%}")

    if output:
        output_data = {"timestamp": datetime.now().isoformat(), "model": model, "dataset": dataset, "results": {}}
        if "strict" in results:
            output_data["results"]["strict"] = {"accuracy": results["strict"]["drift_report"]["summary"].get("accuracy", 0),
                                                 "error_patterns": results["strict"]["drift_report"].get("error_patterns", {})}
        if "fuzzy" in results:
            output_data["results"]["fuzzy"] = {"similarity": results["fuzzy"]["drift_report"].get("average_similarity", 0)}
        with open(output, 'w') as f:
            json.dump(output_data, f, indent=2)
        console.print(f"\n[green]Results saved: {output}[/green]")


@test.command("compare")
@click.option("--fingerprint", "-f", required=True, help="Fingerprint ID")
@click.option("--fingerprint-path", default="./fingerprints")
@click.option("--results-path", default="./test_results")
@click.option("--model", required=True, help="Model to test")
@click.option("--baseline", help="Baseline model to compare against")
def compare_model(fingerprint, fingerprint_path, results_path, model, baseline):
    """Run cross-model compatibility test."""
    console.print(Panel.fit(f"[bold blue]Cross-Model Test[/bold blue]\nFingerprint: {fingerprint}\nModel: {model}", title="Decomp"))

    tester = CrossModelTester(fingerprint_path, results_path)
    manager = DomainFingerprintManager(fingerprint_path)
    info = run_async(manager.get_fingerprint_info(fingerprint))

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Testing...", total=None)
        try:
            test_id = run_async(tester.run_compatibility_test(
                fingerprint_id=fingerprint,
                fingerprint_version=info["current_version"],
                test_model_config={"model": model, "api_key": os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY")},
                baseline_model=baseline
            ))
            progress.update(task, completed=True)
            results = run_async(tester.get_test_results(test_id))
            console.print(f"\n[green]✓ Test: {test_id}[/green]")
            console.print(f"[bold]Compatibility: {results.get('compatibility_score', 0):.2%}[/bold]")
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]")


# =============================================================================
# Utility Commands
# =============================================================================

@cli.command("init")
@click.argument("path")
def init_workspace(path):
    """Initialize a new workspace."""
    WorkspaceManager(path)
    console.print(f"[green]✓ Workspace initialized: {path}[/green]")


@cli.command("models")
def list_models():
    """Show supported models (via litellm)."""
    console.print(Panel.fit(
        "[bold]Supported Model Formats[/bold]\n\n"
        "[cyan]OpenAI:[/cyan] openai/gpt-4, openai/gpt-3.5-turbo\n"
        "[cyan]Anthropic:[/cyan] anthropic/claude-3-opus, anthropic/claude-3-sonnet\n"
        "[cyan]Ollama:[/cyan] ollama/llama3, ollama/mistral\n"
        "[cyan]Others:[/cyan] groq/llama3-70b, together_ai/meta-llama/Llama-3-70b\n\n"
        "[dim]Set API keys: OPENAI_API_KEY, ANTHROPIC_API_KEY[/dim]",
        title="Litellm Models"
    ))


# Register registry commands
cli.add_command(registry_group)


def main():
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
