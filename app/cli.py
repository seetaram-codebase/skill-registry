"""CLI tool for running the FastAPI Skill Management API."""

import click
import uvicorn
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


@click.group()
def cli():
    """Skill Management API CLI."""
    pass


@cli.command()
@click.option(
    "--host",
    default="0.0.0.0",
    help="Host to bind the server to",
    show_default=True,
)
@click.option(
    "--port",
    default=8000,
    type=int,
    help="Port to bind the server to",
    show_default=True,
)
@click.option(
    "--reload",
    is_flag=True,
    default=False,
    help="Enable auto-reload on code changes",
)
@click.option(
    "--workers",
    default=1,
    type=int,
    help="Number of worker processes",
    show_default=True,
)
@click.option(
    "--log-level",
    type=click.Choice(["critical", "error", "warning", "info", "debug"]),
    default="info",
    help="Logging level",
    show_default=True,
)
def run(host, port, reload, workers, log_level):
    """Run the FastAPI server."""
    click.echo("Starting Skill Management API...")
    click.echo(f"  Host: {host}")
    click.echo(f"  Port: {port}")
    click.echo(f"  Reload: {reload}")
    click.echo(f"  Workers: {workers}")
    click.echo(f"  Log Level: {log_level}")
    click.echo()
    click.echo("📚 API Documentation: http://localhost:8000/docs")
    click.echo("🔧 Alternative Docs: http://localhost:8000/redoc")
    click.echo("💚 Health Check: http://localhost:8000/health")
    click.echo()

    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=reload,
        workers=workers,
        log_level=log_level,
    )


@cli.command()
def test():
    """Run tests."""
    import subprocess

    click.echo("Running tests...")
    result = subprocess.run(
        ["pytest", "app/tests", "-v"],
        cwd=Path(__file__).parent.parent,
    )
    exit(result.returncode)


@cli.command()
@click.option(
    "--verbose",
    is_flag=True,
    default=False,
    help="Verbose output",
)
def lint(verbose):
    """Lint code."""
    import subprocess

    click.echo("Running linting checks...")

    commands = [
        ["ruff", "check", "app/"],
        ["mypy", "app/"],
    ]

    for cmd in commands:
        if verbose:
            cmd.append("--verbose")

        result = subprocess.run(cmd, cwd=Path(__file__).parent.parent)
        if result.returncode != 0:
            click.echo(f"Linting failed: {' '.join(cmd)}", err=True)
            exit(result.returncode)

    click.echo("✓ All linting checks passed")


@cli.command()
def format():
    """Format code."""
    import subprocess

    click.echo("Formatting code...")

    commands = [
        ["black", "app/"],
        ["ruff", "check", "app/", "--fix"],
    ]

    for cmd in commands:
        result = subprocess.run(cmd, cwd=Path(__file__).parent.parent)
        if result.returncode != 0:
            click.echo(f"Formatting failed: {' '.join(cmd)}", err=True)
            exit(result.returncode)

    click.echo("✓ Code formatted successfully")


@cli.command()
def docs():
    """Open API documentation in browser."""
    import webbrowser

    click.echo("Opening API documentation...")
    webbrowser.open("http://localhost:8000/docs")


@cli.command()
@click.option(
    "--endpoint",
    default="http://localhost:8000",
    help="API endpoint URL",
    show_default=True,
)
def health(endpoint):
    """Check API health."""
    import httpx
    import json

    click.echo(f"Checking health of {endpoint}...")

    try:
        response = httpx.get(f"{endpoint}/health", timeout=5)

        if response.status_code == 200:
            data = response.json()
            click.echo(click.style("✓ API is healthy", fg="green"))
            click.echo(f"  Status: {data['status']}")
            click.echo(f"  Version: {data['version']}")
            click.echo(f"  Services:")
            for service, status in data['services'].items():
                color = "green" if status == "healthy" else "yellow"
                click.echo(f"    - {service}: {click.style(status, fg=color)}")
        else:
            click.echo(
                click.style(f"✗ API returned status {response.status_code}", fg="red"),
                err=True,
            )
            exit(1)

    except Exception as e:
        click.echo(
            click.style(f"✗ Failed to connect: {e}", fg="red"),
            err=True,
        )
        exit(1)


if __name__ == "__main__":
    cli()
