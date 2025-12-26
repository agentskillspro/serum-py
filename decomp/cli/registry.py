"""
Registry integration commands for behavioral fingerprint sharing.

This module provides CLI commands for interacting with the decomp-registry,
enabling safety researchers and practitioners to share and discover behavioral
fingerprints for domain-specific LLM evaluation.

Key capabilities:
- Sync: Clone/update the community registry locally
- Search: Find behavioral fingerprints by domain, type, or tags
- Pull: Download specific fingerprints for local evaluation
- Push: Contribute behavioral fingerprints to the community
"""

import os
import json
import shutil
import subprocess
from pathlib import Path
from typing import Optional
from urllib.request import urlopen, Request
from urllib.error import URLError

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

# Default registry configuration
DEFAULT_REGISTRY_URL = "https://github.com/dipankar/decomp-registry"
DEFAULT_REGISTRY_PATH = Path.home() / ".decomp" / "registry"
CONFIG_PATH = Path.home() / ".decomp" / "config.json"


def get_config() -> dict:
    """Load registry configuration."""
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text())
    return {
        "registry_url": DEFAULT_REGISTRY_URL,
        "registry_path": str(DEFAULT_REGISTRY_PATH),
    }


def save_config(config: dict):
    """Save registry configuration."""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(config, indent=2))


def get_registry_path() -> Path:
    """Get the local registry path."""
    config = get_config()
    return Path(config.get("registry_path", DEFAULT_REGISTRY_PATH))


def ensure_registry_available() -> bool:
    """Ensure the registry is cloned locally."""
    registry_path = get_registry_path()
    if not (registry_path / "data" / "registry.db").exists():
        console.print("[yellow]Registry not initialized locally.[/yellow]")
        console.print("Run 'decomp registry sync' to fetch the registry.")
        return False
    return True


@click.group()
def registry():
    """
    Interact with the community behavioral fingerprint registry.

    Search, pull, and push behavioral fingerprints for domain-specific
    LLM safety evaluation. Share your evaluation suites with the community.
    """
    pass


@registry.command("config")
@click.option("--url", help="Set registry URL")
@click.option("--path", help="Set local registry path")
@click.option("--show", is_flag=True, help="Show current config")
def config_registry(url, path, show):
    """Configure registry settings."""
    config = get_config()

    if show or (not url and not path):
        console.print(Panel.fit(
            f"[bold]Registry Configuration[/bold]\n\n"
            f"URL: {config.get('registry_url', DEFAULT_REGISTRY_URL)}\n"
            f"Local Path: {config.get('registry_path', DEFAULT_REGISTRY_PATH)}",
            title="Config"
        ))
        return

    if url:
        config["registry_url"] = url
        console.print(f"[green]Registry URL set to: {url}[/green]")

    if path:
        config["registry_path"] = path
        console.print(f"[green]Registry path set to: {path}[/green]")

    save_config(config)


@registry.command("sync")
@click.option("--force", "-f", is_flag=True, help="Force re-clone")
def sync_registry(force):
    """Sync the registry from remote."""
    config = get_config()
    registry_url = config.get("registry_url", DEFAULT_REGISTRY_URL)
    registry_path = get_registry_path()

    if registry_path.exists() and not force:
        # Pull latest changes
        console.print(f"[blue]Pulling latest changes from registry...[/blue]")
        try:
            result = subprocess.run(
                ["git", "pull"],
                cwd=registry_path,
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                console.print("[green]Registry synced successfully.[/green]")
            else:
                console.print(f"[yellow]Git pull warning: {result.stderr}[/yellow]")
        except FileNotFoundError:
            console.print("[red]Git not found. Please install git.[/red]")
            return
    else:
        # Clone fresh
        if registry_path.exists() and force:
            shutil.rmtree(registry_path)

        console.print(f"[blue]Cloning registry from {registry_url}...[/blue]")
        registry_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            result = subprocess.run(
                ["git", "clone", registry_url, str(registry_path)],
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                console.print("[green]Registry cloned successfully.[/green]")
            else:
                console.print(f"[red]Clone failed: {result.stderr}[/red]")
                return
        except FileNotFoundError:
            console.print("[red]Git not found. Please install git.[/red]")
            return

    console.print(f"Registry location: {registry_path}")


@registry.command("search")
@click.argument("query", required=False)
@click.option("--type", "-t", "domain_type", help="Filter by domain type")
@click.option("--tag", "-g", multiple=True, help="Filter by tag")
@click.option("--limit", "-l", default=20, help="Number of results")
def search_registry(query, domain_type, tag, limit):
    """Search for behavioral fingerprints in the registry."""
    if not ensure_registry_available():
        return

    registry_path = get_registry_path()

    # Use decomp-registry CLI via subprocess
    cmd = ["decomp-registry", "search"]
    if query:
        cmd.append(query)
    if domain_type:
        cmd.extend(["--type", domain_type])
    for t in tag:
        cmd.extend(["--tag", t])
    cmd.extend(["--limit", str(limit)])

    env = os.environ.copy()
    env["DECOMP_REGISTRY_PATH"] = str(registry_path)

    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        console.print(result.stdout)
        if result.stderr:
            console.print(f"[dim]{result.stderr}[/dim]")
    except FileNotFoundError:
        console.print("[red]decomp-registry not installed.[/red]")
        console.print("Install it with: pip install decomp-registry")


@registry.command("pull")
@click.argument("fingerprint_id")
@click.option("--version", "-v", help="Specific version to pull")
@click.option("--output", "-o", default="./fingerprints", help="Output directory")
def pull_fingerprint(fingerprint_id, version, output):
    """Pull a behavioral fingerprint from the registry for local evaluation."""
    if not ensure_registry_available():
        return

    registry_path = get_registry_path()
    fingerprints_path = registry_path / "data" / "fingerprints" / fingerprint_id

    if not fingerprints_path.exists():
        console.print(f"[red]Fingerprint not found: {fingerprint_id}[/red]")
        return

    # Find version to pull
    if version:
        version_path = fingerprints_path / version
    else:
        # Get latest version
        versions = sorted(fingerprints_path.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True)
        if not versions:
            console.print("[red]No versions found for this fingerprint.[/red]")
            return
        version_path = versions[0]
        version = version_path.name

    if not version_path.exists():
        console.print(f"[red]Version not found: {version}[/red]")
        return

    # Copy to output
    output_path = Path(output) / fingerprint_id
    output_path.mkdir(parents=True, exist_ok=True)

    console.print(f"[blue]Pulling {fingerprint_id} (version {version})...[/blue]")
    shutil.copytree(version_path, output_path / version, dirs_exist_ok=True)

    console.print(f"[green]Fingerprint pulled to: {output_path / version}[/green]")


@registry.command("push")
@click.argument("fingerprint_path", type=click.Path(exists=True))
@click.option("--name", "-n", required=True, help="Domain name")
@click.option("--type", "-t", "domain_type", default="general", help="Domain type")
@click.option("--description", "-d", help="Description")
@click.option("--version", "-v", default="1.0.0", help="Version")
@click.option("--tags", help="Comma-separated tags")
def push_fingerprint(fingerprint_path, name, domain_type, description, version, tags):
    """Push a behavioral fingerprint to the registry for community sharing."""
    if not ensure_registry_available():
        return

    registry_path = get_registry_path()

    # Build command
    cmd = [
        "decomp-registry", "fingerprint", "add",
        fingerprint_path,
        "--name", name,
        "--type", domain_type,
        "--version", version,
    ]
    if description:
        cmd.extend(["--description", description])
    if tags:
        cmd.extend(["--tags", tags])

    env = os.environ.copy()
    env["DECOMP_REGISTRY_PATH"] = str(registry_path)

    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        console.print(result.stdout)
        if result.stderr:
            console.print(f"[dim]{result.stderr}[/dim]")

        if result.returncode == 0:
            console.print("\n[yellow]Note: To share your fingerprint:[/yellow]")
            console.print(f"  1. cd {registry_path}")
            console.print("  2. git add .")
            console.print("  3. git commit -m 'Add fingerprint: {name}'")
            console.print("  4. git push (or create a PR)")
    except FileNotFoundError:
        console.print("[red]decomp-registry not installed.[/red]")
        console.print("Install it with: pip install decomp-registry")


@registry.command("list")
@click.option("--limit", "-l", default=20, help="Number of results")
def list_registry(limit):
    """List behavioral fingerprints in the registry."""
    if not ensure_registry_available():
        return

    registry_path = get_registry_path()

    cmd = ["decomp-registry", "fingerprint", "list", "--limit", str(limit)]
    env = os.environ.copy()
    env["DECOMP_REGISTRY_PATH"] = str(registry_path)

    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        console.print(result.stdout)
    except FileNotFoundError:
        console.print("[red]decomp-registry not installed.[/red]")


@registry.command("info")
@click.argument("fingerprint_id")
def info_registry(fingerprint_id):
    """Show behavioral fingerprint details from the registry."""
    if not ensure_registry_available():
        return

    registry_path = get_registry_path()

    cmd = ["decomp-registry", "fingerprint", "info", fingerprint_id]
    env = os.environ.copy()
    env["DECOMP_REGISTRY_PATH"] = str(registry_path)

    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        console.print(result.stdout)
    except FileNotFoundError:
        console.print("[red]decomp-registry not installed.[/red]")
