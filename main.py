#!/usr/bin/env python3
"""
Release Notes Generator CLI

This tool collects git logs from multiple repositories and generates
release notes using LM Studio API.
"""

import click
import sys
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.release_notes_generator import ReleaseNotesGenerator


@click.command()
@click.option(
    '--release-name', '-r',
    required=True,
    help='Name of the release (used for output directory and file names)'
)
@click.option(
    '--config', '-c',
    default='config.yaml',
    help='Path to configuration file (default: config.yaml)'
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Enable verbose logging'
)
def generate_release_notes(release_name: str, config: str, verbose: bool):
    """Generate release notes from git repositories using LM Studio API."""
    
    # Check if config file exists
    config_path = Path(config)
    if not config_path.exists():
        click.echo(f"❌ Configuration file not found: {config}", err=True)
        click.echo("Please create a config.yaml file or specify a different config file with --config")
        sys.exit(1)
    
    try:
        # Initialize the generator
        generator = ReleaseNotesGenerator(str(config_path))
        
        # Set logging level
        if verbose:
            import logging
            logging.getLogger().setLevel(logging.DEBUG)
        
        click.echo(f"🚀 Starting release notes generation for: {release_name}")
        
        # Generate release notes
        success = generator.generate_release_notes(release_name)
        
        if success:
            click.echo("✅ Release notes generated successfully!")
            click.echo(f"📁 Check the output directory: {generator.config['output']['root_path']}/{release_name}")
        else:
            click.echo("❌ Failed to generate release notes. Check the logs for details.", err=True)
            sys.exit(1)
            
    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)


@click.command()
@click.option(
    '--config', '-c',
    default='config.yaml',
    help='Path to configuration file (default: config.yaml)'
)
def test_connection(config: str):
    """Test connection to LM Studio API."""
    
    config_path = Path(config)
    if not config_path.exists():
        click.echo(f"❌ Configuration file not found: {config}", err=True)
        sys.exit(1)
    
    try:
        generator = ReleaseNotesGenerator(str(config_path))
        
        click.echo("🔍 Testing LM Studio API connection...")
        
        if generator.llm_client.test_connection():
            click.echo("✅ LM Studio API is accessible!")
        else:
            click.echo("❌ Cannot connect to LM Studio API. Please check if LM Studio is running.")
            sys.exit(1)
            
    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)


@click.group()
def cli():
    """Release Notes Generator - Generate release notes from git repositories using LM Studio."""
    pass


# Add commands to the CLI group
cli.add_command(generate_release_notes, name='generate')
cli.add_command(test_connection, name='test')


if __name__ == '__main__':
    cli()