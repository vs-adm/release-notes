# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

### Environment Setup
```bash
# Install dependencies and create virtual environment
uv sync

# Run in virtual environment
uv run python main.py [command]

# Or activate environment first
uv shell
```

### Primary Commands
```bash
# Generate release notes (main functionality)
uv run python main.py generate --release-name "v1.0.0"

# Test LM Studio API connection
uv run python main.py test

# View available commands
uv run python main.py --help
```

### Code Quality (configured but not actively used)
```bash
# Code formatting
uv run black src/ main.py
uv run isort src/ main.py

# Linting
uv run flake8 src/ main.py

# Testing (framework configured)
uv run pytest
```

## Architecture Overview

This is a CLI tool that orchestrates git log collection and AI-powered release note generation across multiple repositories.

### Core Components

**ReleaseNotesGenerator** (`src/release_notes_generator.py`): Main orchestrator class that coordinates the entire workflow. Loads YAML configuration, initializes components, and manages the generation pipeline.

**GitLogCollector** (`src/git_collector.py`): Handles git operations across multiple repositories. Collects detailed commit logs between configurable git references (branches, tags, commits, etc.). Typically compares dev branch against main/release branch, but supports any valid git references. Uses GitPython library with detailed formatting that includes commit hash, author, timestamp, subject, and full commit body.

**LMStudioClient** (`src/llm_client.py`): OpenAI-compatible API client for LM Studio. Handles two types of requests: individual repository release note generation and combination of multiple release notes. Includes response cleaning to filter out `<think>...</think>` blocks that some models may include.

### Configuration-Driven Design

The tool is heavily configuration-driven via `config.yaml`:
- **API settings**: LM Studio endpoint, model, token limits, temperature
- **Repository mapping**: Root path + list of repository directory names  
- **Git reference configuration**: Configurable git references (branches, tags, commits) for comparison
- **Prompt templates**: Customizable prompts for individual and combined generation
- **Output settings**: Where to save generated files

### Processing Flow

1. **Configuration Loading**: YAML config parsed and validated
2. **Repository Discovery**: Multiple git repositories scanned from configured root path
3. **Git Log Collection**: Detailed commit logs extracted between configured git references
4. **Individual Processing**: Each repository's log sent to LM Studio for release note generation
5. **Combination**: All individual notes combined into unified release document
6. **Structured Output**: Raw logs, individual notes, combined notes, and summary saved in organized directory structure

### Output Organization

Generated files follow a structured hierarchy:
```
release-notes/[release-name]/
├── raw_logs/           # Original git log outputs
├── individual_notes/   # Per-repository release notes
├── [release-name]_combined_release_notes.md
└── generation_summary.txt
```

### Key Design Decisions

- **Full commit messages by default**: Git log format includes complete commit bodies, not just subjects
- **OpenAI compatibility**: LM Studio client follows OpenAI chat completions API
- **Modular architecture**: Each component (git, LLM, orchestration) is separate and testable
- **Response filtering**: Automatically removes model "thinking" artifacts from responses
- **Error resilience**: Continues processing other repositories if individual ones fail

## Configuration Notes

The `config.yaml` requires:
- LM Studio running with API enabled on configured endpoint
- Git repositories with the specified git references
- Sufficient disk space in output directory
- Network connectivity to LM Studio API

Git reference comparison logic collects all commits reachable from `dev_branch` that aren't reachable from `main_branch`. This works with any valid git references - branches, tags, commit hashes, etc.