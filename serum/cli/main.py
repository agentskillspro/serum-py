"""
Comprehensive CLI for Serum - Domain-Specific LLM Fingerprinting Framework.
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
@click.version_option(version="0.2.0", prog_name="serum")
def cli():
    """
    Serum - Domain-Specific LLM Fingerprinting Framework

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
        title="Serum"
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
    console.print(Panel.fit(f"[bold blue]Generating Dataset[/bold blue]\nDocument: {document}\nModel: {model}", title="Serum"))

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
    console.print(Panel.fit(f"[bold blue]Running Test[/bold blue]\nModel: {model}\nDataset: {dataset}\nMode: {mode}", title="Serum"))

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
    console.print(Panel.fit(f"[bold blue]Cross-Model Test[/bold blue]\nFingerprint: {fingerprint}\nModel: {model}", title="Serum"))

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


@test.command("eval")
@click.argument("fingerprint_path", type=click.Path(exists=True))
@click.option("--model", "-m", required=True, help="Model to evaluate (e.g., openai/gpt-4)")
@click.option("--version", "-v", help="Fingerprint version (defaults to latest)")
@click.option("--mode", default="both", type=click.Choice(["strict", "fuzzy", "both"]))
@click.option("--engine", "-e", type=click.Choice(["auto", "native", "inspect", "lm-eval"]),
              default="auto", help="Evaluation engine (auto-detects best available)")
@click.option("--output", "-o", help="Output file for results (JSON)")
def eval_fingerprint(fingerprint_path, model, version, mode, engine, output):
    """
    Evaluate a model against a behavioral fingerprint.

    Uses the best available evaluation engine (auto-detect) or a specified one.
    Supports multiple engines:
    - auto: Automatically select best available (default)
    - native: Built-in serum evaluation
    - inspect: UK AISI Inspect AI framework
    - lm-eval: EleutherAI lm-evaluation-harness

    Example:
        serum test eval ./fingerprints/fp_legal_abc123 -m openai/gpt-4
        serum test eval ./fingerprints/fp_legal_abc123 -m openai/gpt-4 --engine inspect
    """
    from ..engines import get_engine, EngineType

    # Map string to EngineType
    engine_map = {
        "auto": EngineType.AUTO,
        "native": EngineType.NATIVE,
        "inspect": EngineType.INSPECT,
        "lm-eval": EngineType.LM_EVAL,
    }

    console.print(Panel.fit(
        f"[bold blue]Behavioral Evaluation[/bold blue]\n"
        f"Fingerprint: {fingerprint_path}\n"
        f"Model: {model}\n"
        f"Engine: {engine}",
        title="Serum"
    ))

    try:
        # Get the engine
        engine_type = engine_map[engine]
        eval_engine = get_engine(engine_type, verbose=True)
        console.print(f"[dim]Using engine: {eval_engine.get_name()}[/dim]")

    except ValueError as e:
        console.print(f"[red]Engine error: {e}[/red]")
        return

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task(f"Running {eval_engine.get_name()} evaluation...", total=None)
        try:
            result = run_async(eval_engine.run_evaluation(
                Path(fingerprint_path),
                model,
                version=version,
                mode=mode,
            ))
            progress.update(task, completed=True)

        except Exception as e:
            console.print(f"\n[red]Evaluation error: {e}[/red]")
            return

    # Display results
    if result.success:
        console.print(f"\n[green]✓ Evaluation completed[/green]")
        console.print(f"  Engine: {result.engine.value}")
        console.print(f"  Model: {result.model}")
        console.print(f"  Fingerprint: {result.fingerprint_id} v{result.fingerprint_version}")
        console.print(f"  Time: {result.execution_time_seconds:.1f}s")

        console.print(f"\n[bold]Scores:[/bold]")
        console.print(f"  Overall: {result.overall_score:.2%}")
        if result.accuracy is not None:
            console.print(f"  Accuracy: {result.accuracy:.2%}")
        if result.semantic_similarity is not None:
            console.print(f"  Semantic Similarity: {result.semantic_similarity:.2%}")

        if result.metrics:
            console.print(f"\n[bold]Metrics:[/bold]")
            for key, value in result.metrics.items():
                console.print(f"  {key}: {value:.4f}")

        if result.error_patterns:
            console.print(f"\n[yellow]Error Patterns:[/yellow]")
            for pattern, count in result.error_patterns.items():
                console.print(f"  {pattern}: {count}")

    else:
        console.print(f"\n[red]Evaluation failed[/red]")
        for error in result.errors:
            console.print(f"  - {error}")

    # Save results if output specified
    if output:
        output_data = {
            "success": result.success,
            "engine": result.engine.value,
            "model": result.model,
            "fingerprint_id": result.fingerprint_id,
            "fingerprint_version": result.fingerprint_version,
            "overall_score": result.overall_score,
            "accuracy": result.accuracy,
            "semantic_similarity": result.semantic_similarity,
            "metrics": result.metrics,
            "error_patterns": result.error_patterns,
            "execution_time_seconds": result.execution_time_seconds,
            "timestamp": result.timestamp.isoformat(),
            "errors": result.errors,
        }
        with open(output, 'w') as f:
            json.dump(output_data, f, indent=2)
        console.print(f"\n[green]Results saved: {output}[/green]")


@test.command("engines")
def list_engines():
    """List available evaluation engines."""
    from ..engines import get_engine_info

    info = get_engine_info()

    table = Table(title="Evaluation Engines")
    table.add_column("Engine", style="cyan")
    table.add_column("Available", justify="center")
    table.add_column("Description")
    table.add_column("Requirements", style="dim")

    for engine in info:
        available = "[green]Yes[/green]" if engine["available"] else "[red]No[/red]"
        reqs = ", ".join(engine["requirements"]) if engine["requirements"] else "none"
        table.add_row(
            engine["name"],
            available,
            engine["description"],
            reqs,
        )

    console.print(table)
    console.print("\n[dim]Use 'serum test eval --engine <engine>' to specify an engine[/dim]")
    console.print("[dim]Use 'serum test eval --engine auto' for automatic selection[/dim]")


# =============================================================================
# Export Commands
# =============================================================================

@cli.group()
def export():
    """Export fingerprints to external evaluation frameworks."""
    pass


@export.command("inspect")
@click.argument("fingerprint_path", type=click.Path(exists=True))
@click.option("--output", "-o", required=True, help="Output directory for exported task")
@click.option("--version", "-v", help="Specific version to export")
@click.option("--name", "-n", help="Custom task name (defaults to domain name)")
def export_inspect(fingerprint_path, output, version, name):
    """Export a fingerprint to Inspect AI format.

    Creates an Inspect AI task package with:
    - task.py: @task decorated function
    - dataset.json: Sample objects
    - README.md: Usage documentation

    Example:
        serum export inspect ./fingerprints/fp_legal_abc123 -o ./tasks/legal
    """
    from ..export import InspectExporter

    console.print(Panel.fit(
        f"[bold blue]Exporting to Inspect AI[/bold blue]\n"
        f"Source: {fingerprint_path}\n"
        f"Output: {output}",
        title="Export"
    ))

    exporter = InspectExporter(verbose=True)

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Exporting to Inspect format...", total=None)
        try:
            result = exporter.export(
                Path(fingerprint_path),
                Path(output),
                version=version,
                task_name=name,
            )
            progress.update(task, completed=True)

            if result.success:
                console.print(f"\n[green]✓ Exported {result.task_count} samples[/green]")
                console.print(f"  Task name: {result.metadata.get('task_name')}")
                console.print(f"  Scorer: {result.metadata.get('scorer')}")
                console.print(f"  Files: {', '.join(result.files_created)}")
                console.print(f"\n[dim]Run with: inspect eval {output}/task.py --model openai/gpt-4[/dim]")
            else:
                console.print(f"\n[red]Export failed: {result.errors}[/red]")
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]")


@export.command("lm-eval")
@click.argument("fingerprint_path", type=click.Path(exists=True))
@click.option("--output", "-o", required=True, help="Output directory for exported task")
@click.option("--version", "-v", help="Specific version to export")
@click.option("--name", "-n", help="Custom task name (defaults to domain name)")
def export_lm_eval(fingerprint_path, output, version, name):
    """Export a fingerprint to lm-evaluation-harness format.

    Creates an lm-eval task package with:
    - task.yaml: Task configuration
    - dataset.jsonl: Evaluation data
    - README.md: Usage documentation

    Example:
        serum export lm-eval ./fingerprints/fp_legal_abc123 -o ./tasks/legal
    """
    from ..export import LMEvalExporter

    console.print(Panel.fit(
        f"[bold blue]Exporting to lm-eval-harness[/bold blue]\n"
        f"Source: {fingerprint_path}\n"
        f"Output: {output}",
        title="Export"
    ))

    exporter = LMEvalExporter(verbose=True)

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Exporting to lm-eval format...", total=None)
        try:
            result = exporter.export(
                Path(fingerprint_path),
                Path(output),
                version=version,
                task_name=name,
            )
            progress.update(task, completed=True)

            if result.success:
                console.print(f"\n[green]✓ Exported {result.task_count} samples[/green]")
                console.print(f"  Task name: {result.metadata.get('task_name')}")
                console.print(f"  Metrics: {', '.join(result.metadata.get('metrics', []))}")
                console.print(f"  Files: {', '.join(result.files_created)}")
                console.print(f"\n[dim]Run with: lm_eval --tasks {result.metadata.get('task_name')} --include_path {output}[/dim]")
            else:
                console.print(f"\n[red]Export failed: {result.errors}[/red]")
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]")


@export.command("huggingface")
@click.argument("fingerprint_path", type=click.Path(exists=True))
@click.option("--repo", "-r", required=True,
              help="HuggingFace repo ID (e.g., username/dataset-name)")
@click.option("--version", "-v", help="Specific fingerprint version to push")
@click.option("--private", is_flag=True, help="Create private repository")
@click.option("--token", envvar="HF_TOKEN", help="HuggingFace API token")
@click.option("--message", "-m", help="Commit message")
@click.option("--create-pr", is_flag=True, help="Create PR instead of direct push")
@click.option("--local-only", is_flag=True, help="Export locally without pushing")
@click.option("--output", "-o", help="Output directory for local export")
def export_huggingface(fingerprint_path, repo, version, private, token,
                       message, create_pr, local_only, output):
    """Push a behavioral fingerprint to HuggingFace Hub.

    Exports the fingerprint as a HuggingFace dataset with:
    - JSONL data files
    - Dataset card (README.md)
    - Fingerprint metadata

    Examples:

        # Push to HuggingFace Hub
        serum export huggingface ./fingerprints/fp_legal_abc123 -r myuser/legal-eval

        # Push as private dataset
        serum export huggingface ./fingerprints/fp_legal_abc123 -r myuser/legal-eval --private

        # Export locally first (for review)
        serum export huggingface ./fingerprints/fp_legal_abc123 --local-only -o ./hf_export

        # Create PR instead of direct push (for org repos)
        serum export huggingface ./fingerprints/fp_legal_abc123 -r myorg/legal-eval --create-pr
    """
    try:
        from ..export.hf_hub_exporter import HFHubExporter
    except ImportError:
        console.print("[red]Error: huggingface_hub not installed[/red]")
        console.print("Install with: pip install 'serum[hf]'")
        return

    console.print(Panel.fit(
        f"[bold blue]{'Exporting' if local_only else 'Pushing'} to HuggingFace[/bold blue]\n"
        f"Source: {fingerprint_path}\n"
        f"{'Output: ' + output if local_only else 'Repository: ' + repo}",
        title="HuggingFace Export"
    ))

    exporter = HFHubExporter(token=token, verbose=True)

    if local_only:
        # Local export only
        if not output:
            output = "./hf_export"

        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
                     console=console) as progress:
            task = progress.add_task("Exporting to HuggingFace format...", total=None)
            try:
                result = exporter.export(
                    Path(fingerprint_path),
                    Path(output),
                    version=version,
                )
                progress.update(task, completed=True)

                if result.success:
                    console.print(f"\n[green]✓ Exported {result.task_count} instructions[/green]")
                    console.print(f"  Files: {', '.join(result.files_created)}")
                    console.print(f"  Output: {output}")
                    console.print(f"\n[dim]Review and then push with:[/dim]")
                    console.print(f"  huggingface-cli upload {repo} {output} --repo-type dataset")
                else:
                    console.print(f"\n[red]Export failed: {result.errors}[/red]")
            except Exception as e:
                console.print(f"\n[red]Error: {e}[/red]")
    else:
        # Push to Hub
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
                     console=console) as progress:
            task = progress.add_task("Pushing to HuggingFace Hub...", total=None)
            try:
                result = exporter.push_to_hub(
                    fingerprint_path=Path(fingerprint_path),
                    repo_id=repo,
                    version=version,
                    private=private,
                    commit_message=message,
                    create_pr=create_pr,
                )
                progress.update(task, completed=True)

                if result.get("success"):
                    console.print(f"\n[green]✓ Successfully pushed to HuggingFace Hub[/green]")
                    console.print(f"  Repository: {result['repo_id']}")
                    console.print(f"  URL: {result['repo_url']}")
                    console.print(f"  Version: {result['version']}")
                    console.print(f"  Instructions: {result['instruction_count']}")
                    if private:
                        console.print(f"  [dim]Visibility: Private[/dim]")
                    if create_pr:
                        console.print(f"\n[yellow]Pull request created for review[/yellow]")
                else:
                    console.print(f"\n[red]Push failed: {result.get('errors', ['Unknown error'])}[/red]")
            except Exception as e:
                console.print(f"\n[red]Error: {e}[/red]")


@export.command("list-formats")
def list_export_formats():
    """List available export formats."""
    table = Table(title="Available Export Formats")
    table.add_column("Format", style="cyan")
    table.add_column("Framework", style="magenta")
    table.add_column("Description")

    table.add_row(
        "inspect",
        "Inspect AI",
        "UK AISI's evaluation framework for LLM safety"
    )
    table.add_row(
        "lm-eval",
        "lm-evaluation-harness",
        "EleutherAI's academic benchmarking framework"
    )
    table.add_row(
        "huggingface",
        "HuggingFace Hub",
        "Push as HF dataset for community sharing"
    )

    console.print(table)
    console.print("\n[dim]Use 'serum export <format> --help' for format-specific options[/dim]")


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


# =============================================================================
# HuggingFace Integration Commands
# =============================================================================

@cli.command("from-hf")
@click.argument("dataset_id")
@click.option("--name", "-n", default=None, help="Name for the fingerprint (default: dataset name)")
@click.option("--output", "-o", default="./fingerprints", help="Output directory")
@click.option("--type", "domain_type", default=None, help="Domain type (auto-detected for known datasets)")
@click.option("--split", default="train", help="Dataset split to use")
@click.option("--max-samples", default=1000, help="Maximum samples to include")
@click.option("--instruction-col", default=None, help="Column for instruction/question")
@click.option("--input-col", default=None, help="Column for context/input")
@click.option("--output-col", default=None, help="Column for expected output")
@click.option("--list-presets", is_flag=True, help="List available dataset presets")
def from_huggingface(dataset_id, name, output, domain_type, split, max_samples,
                     instruction_col, input_col, output_col, list_presets):
    """Create a fingerprint from a HuggingFace dataset.

    Examples:

        # Import with auto-detected preset
        serum from-hf tatsu-lab/alpaca --max-samples 500

        # Import with custom column mapping
        serum from-hf my-org/dataset --instruction-col prompt --output-col response

        # List available presets
        serum from-hf --list-presets dummy
    """
    try:
        from ..integrations.huggingface import HFDatasetAdapter, list_presets as get_presets
    except ImportError:
        console.print("[red]Error: HuggingFace datasets not installed[/red]")
        console.print("Install with: pip install 'serum[hf]'")
        return

    # List presets mode
    if list_presets:
        table = Table(title="Available Dataset Presets")
        table.add_column("Dataset ID", style="cyan")
        table.add_column("Description", style="white")

        for dataset, desc in get_presets().items():
            table.add_row(dataset, desc)

        console.print(table)
        return

    # Create adapter
    adapter = HFDatasetAdapter(dataset_id, split=split)

    # Check for preset
    preset = adapter.get_preset()
    if preset:
        console.print(f"[green]Using preset for {dataset_id}[/green]")

    # Use dataset name if no name provided
    if name is None:
        name = dataset_id.split("/")[-1].replace("-", " ").title()

    console.print(Panel.fit(
        f"[bold blue]Importing from HuggingFace[/bold blue]\n"
        f"Dataset: {dataset_id}\n"
        f"Name: {name}\n"
        f"Split: {split}\n"
        f"Max samples: {max_samples}",
        title="HuggingFace Import"
    ))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        progress.add_task("Loading dataset and creating fingerprint...", total=None)

        # Build kwargs
        kwargs = {
            "name": name,
            "max_samples": max_samples,
        }
        if domain_type:
            kwargs["domain_type"] = domain_type
        if instruction_col:
            kwargs["instruction_col"] = instruction_col
        if input_col:
            kwargs["input_col"] = input_col
        if output_col:
            kwargs["output_col"] = output_col

        try:
            fp_path = adapter.save_fingerprint(
                output_dir=Path(output) / name.lower().replace(" ", "_"),
                **kwargs
            )
            console.print(f"\n[green]✓ Fingerprint created: {fp_path}[/green]")
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]")
            raise click.Abort()


@cli.command("hf-presets")
def list_hf_presets():
    """List available HuggingFace dataset presets."""
    try:
        from ..integrations.huggingface import list_presets
    except ImportError:
        console.print("[red]Error: HuggingFace datasets not installed[/red]")
        console.print("Install with: pip install 'serum[hf]'")
        return

    table = Table(title="HuggingFace Dataset Presets")
    table.add_column("Dataset ID", style="cyan")
    table.add_column("Description", style="white")

    for dataset, desc in list_presets().items():
        table.add_row(dataset, desc)

    console.print(table)
    console.print("\n[dim]Use: serum from-hf <dataset_id> to import[/dim]")


# =============================================================================
# Dashboard Commands
# =============================================================================

@cli.group()
def dashboard():
    """Manage Serum dashboard UI."""
    pass


@dashboard.command("start")
@click.option("--port", "-p", default=8000, help="Dashboard port")
@click.option("--host", "-h", default="127.0.0.1", help="Dashboard host")
@click.option("--fingerprints", "-f", help="Path to fingerprints directory")
@click.option("--results", "-r", help="Path to test results directory")
@click.option("--reload", is_flag=True, help="Enable auto-reload for development")
def start_dashboard(port, host, fingerprints, results, reload):
    """Start the Serum dashboard server.

    Launches a web UI for managing fingerprints, running evaluations,
    and visualizing results.

    Examples:

        # Start with defaults
        serum dashboard start

        # Custom port and directories
        serum dashboard start --port 3000 -f ./my_fingerprints -r ./my_results

        # Development mode with auto-reload
        serum dashboard start --reload
    """
    try:
        from ..dashboard.backend.app import run_server
    except ImportError as e:
        console.print("[red]Error: Dashboard dependencies not installed[/red]")
        console.print(f"[dim]Missing: {e}[/dim]")
        console.print("Install with: pip install 'serum[dashboard]'")
        return

    console.print(Panel.fit(
        f"[bold blue]Starting Serum Dashboard[/bold blue]\n"
        f"Host: {host}\n"
        f"Port: {port}\n"
        f"Fingerprints: {fingerprints or './fingerprints'}\n"
        f"Results: {results or './test_results'}",
        title="Dashboard"
    ))

    console.print(f"\n[green]Dashboard available at: http://{host}:{port}[/green]")
    console.print(f"[dim]API docs at: http://{host}:{port}/docs[/dim]")
    console.print("[dim]Press Ctrl+C to stop[/dim]\n")

    try:
        run_server(
            host=host,
            port=port,
            reload=reload,
            fingerprint_root=fingerprints,
            test_results_root=results,
        )
    except KeyboardInterrupt:
        console.print("\n[yellow]Dashboard stopped[/yellow]")


@dashboard.command("info")
def dashboard_info():
    """Show dashboard configuration and status."""
    try:
        from ..dashboard.backend.config import get_settings
        settings = get_settings()

        console.print(Panel.fit(
            f"[bold]Dashboard Configuration[/bold]\n\n"
            f"[cyan]API Settings:[/cyan]\n"
            f"  Host: {settings.api_host}\n"
            f"  Port: {settings.api_port}\n"
            f"  Prefix: {settings.api_prefix}\n\n"
            f"[cyan]Paths:[/cyan]\n"
            f"  Fingerprints: {settings.fingerprint_root}\n"
            f"  Results: {settings.test_results_root}\n\n"
            f"[cyan]Features:[/cyan]\n"
            f"  Auth: {'Enabled' if settings.auth_enabled else 'Disabled'}\n"
            f"  Rate Limit: {'Enabled' if settings.rate_limit_enabled else 'Disabled'}",
            title="Serum Dashboard"
        ))
    except ImportError:
        console.print("[red]Dashboard dependencies not installed[/red]")
        console.print("Install with: pip install 'serum[dashboard]'")


# =============================================================================
# Shorthand Commands
# =============================================================================

@cli.command("push-hf")
@click.argument("fingerprint_path", type=click.Path(exists=True))
@click.option("--repo", "-r", required=True,
              help="HuggingFace repo ID (e.g., username/dataset-name)")
@click.option("--version", "-v", help="Specific fingerprint version to push")
@click.option("--private", is_flag=True, help="Create private repository")
@click.option("--token", envvar="HF_TOKEN", help="HuggingFace API token")
@click.option("--message", "-m", help="Commit message")
@click.pass_context
def push_hf(ctx, fingerprint_path, repo, version, private, token, message):
    """Shorthand for 'serum export huggingface'.

    Push a behavioral fingerprint to HuggingFace Hub as a dataset.

    Examples:

        serum push-hf ./fingerprints/fp_legal_abc123 -r myuser/legal-eval

        serum push-hf ./fingerprints/fp_legal_abc123 -r myuser/legal-eval --private
    """
    ctx.invoke(export_huggingface,
               fingerprint_path=fingerprint_path,
               repo=repo,
               version=version,
               private=private,
               token=token,
               message=message,
               create_pr=False,
               local_only=False,
               output=None)


# Register registry commands
cli.add_command(registry_group)


def main():
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
