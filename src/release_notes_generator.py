import os
import yaml
import logging
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime

from .git_collector import GitLogCollector
from .llm_client import LMStudioClient
from .diff_summarizer import DiffSummarizer


class ReleaseNotesGenerator:
    """Main class for generating release notes from git repositories."""
    
    def __init__(self, config_path: str):
        self.config_path = Path(config_path)
        self.config = self._load_config(config_path)
        self.prompts = self._load_prompts()
        self.logger = self._setup_logging()
        
        # Initialize components
        self.git_collector = GitLogCollector(
            root_path=self.config['repositories']['root_path'],
            repos=self.config['repositories']['repos'],
            main_branch=self.config['git']['main_branch'],
            dev_branch=self.config['git']['dev_branch']
        )
        
        self.llm_client = LMStudioClient(
            endpoint=self.config['api']['endpoint'],
            model=self.config['api']['model'],
            max_tokens=self.config['api']['max_tokens'],
            temperature=self.config['api']['temperature']
        )
        
        self.diff_summarizer = DiffSummarizer(
            max_tokens_per_diff=self.config.get('diff_settings', {}).get('max_tokens_per_diff', 8000),
            max_tokens_total=self.config.get('diff_settings', {}).get('max_tokens_total', 30000)
        )
    
    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r') as file:
                return yaml.safe_load(file)
        except Exception as e:
            raise Exception(f"Failed to load config: {e}")
    
    def _load_prompts(self) -> dict:
        """Load prompts configuration from separate YAML file."""
        try:
            prompts_path = self.config.get('prompts', {}).get('file_path', 'prompts.yaml')
            # Handle relative paths from the config file directory
            if not Path(prompts_path).is_absolute():
                prompts_path = self.config_path.parent / prompts_path
            
            with open(prompts_path, 'r') as file:
                return yaml.safe_load(file)
        except Exception as e:
            raise Exception(f"Failed to load prompts config: {e}")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)
    
    def generate_release_notes(self, release_name: str) -> bool:
        """Generate complete release notes for all repositories."""
        self.logger.info(f"Starting release notes generation for: {release_name}")
        
        # Test LM Studio connection
        if not self.llm_client.test_connection():
            self.logger.error("Cannot connect to LM Studio API. Please check if LM Studio is running.")
            return False
        
        # Create output directory
        output_dir = Path(self.config['output']['root_path']) / release_name
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Collect git logs with diffs
        self.logger.info("Collecting git logs and diffs from repositories...")
        git_data = self.git_collector.collect_all_logs()
        
        if not git_data:
            self.logger.error("No git logs collected. Check your repository configuration.")
            return False
        
        # Save raw git logs
        self._save_raw_logs(git_data, output_dir)
        
        # Generate individual release notes with diff summaries
        self.logger.info("Generating individual release notes with diff summaries...")
        individual_notes = {}
        
        for repo_name, repo_data in git_data.items():
            self.logger.info(f"Processing {repo_name}...")
            
            # Create enhanced prompt with diff summaries
            if 'commits_with_diffs' in repo_data and repo_data['commits_with_diffs']:
                enhanced_prompt = self.diff_summarizer.create_prompt_with_diffs(
                    repo_name,
                    repo_data['commits_with_diffs'],
                    self.prompts['individual_prompt']
                )
                
                # Generate release notes using the enhanced prompt
                notes = self.llm_client.generate_release_notes(
                    "",  # Empty log since it's already in the prompt
                    enhanced_prompt,
                    repo_name
                )
            else:
                # Fallback to original method if no diff data
                notes = self.llm_client.generate_release_notes(
                    repo_data.get('log', ''),
                    self.prompts['individual_prompt'],
                    repo_name
                )
            
            if notes:
                individual_notes[repo_name] = notes
                self._save_individual_notes(repo_name, notes, output_dir)
                self.logger.info(f"Generated notes for {repo_name}")
            else:
                self.logger.warning(f"Failed to generate notes for {repo_name}")
        
        if not individual_notes:
            self.logger.error("No individual release notes generated.")
            return False
        
        # Combine all release notes
        self.logger.info("Combining all release notes...")
        current_date = datetime.now().strftime('%Y-%m-%d')
        combined_notes = self.llm_client.combine_release_notes(
            individual_notes,
            self.prompts['combination_prompt'],
            release_name,
            current_date
        )
        
        if combined_notes:
            self._save_combined_notes(combined_notes, output_dir, release_name)
            self.logger.info("Combined release notes generated successfully")
        else:
            self.logger.warning("Failed to generate combined release notes")
        
        # Generate summary
        self._generate_summary(release_name, output_dir, len(git_data), len(individual_notes))
        
        self.logger.info(f"Release notes generation completed. Check: {output_dir}")
        return True
    
    def _save_raw_logs(self, git_data: Dict[str, Dict], output_dir: Path):
        """Save raw git logs and diff data to files."""
        raw_dir = output_dir / "raw_logs"
        raw_dir.mkdir(exist_ok=True)
        
        for repo_name, repo_data in git_data.items():
            # Save the original git log
            log_file = raw_dir / f"{repo_name}_git_log.txt"
            with open(log_file, 'w', encoding='utf-8') as f:
                f.write(f"Git log for {repo_name}\n")
                f.write("=" * 50 + "\n\n")
                f.write(repo_data.get('log', ''))
            
            # Save diff summary if available
            if 'commits_with_diffs' in repo_data and repo_data['commits_with_diffs']:
                diff_file = raw_dir / f"{repo_name}_diff_summary.txt"
                with open(diff_file, 'w', encoding='utf-8') as f:
                    f.write(f"Diff summary for {repo_name}\n")
                    f.write("=" * 50 + "\n\n")
                    for commit in repo_data['commits_with_diffs']:
                        f.write(f"Commit: {commit['hash']} - {commit['author']}\n")
                        f.write(f"Subject: {commit['subject']}\n")
                        f.write(f"Files changed: {len(commit.get('files_changed', []))}\n")
                        f.write(f"Diff size: {commit.get('diff_size', 0)} chars\n")
                        f.write("-" * 30 + "\n")
    
    def _save_individual_notes(self, repo_name: str, notes: str, output_dir: Path):
        """Save individual release notes to file."""
        individual_dir = output_dir / "individual_notes"
        individual_dir.mkdir(exist_ok=True)
        
        notes_file = individual_dir / f"{repo_name}_release_notes.md"
        with open(notes_file, 'w', encoding='utf-8') as f:
            f.write(f"# Release Notes - {repo_name}\n\n")
            f.write(notes)
    
    def _save_combined_notes(self, notes: str, output_dir: Path, release_name: str):
        """Save combined release notes to file."""
        combined_file = output_dir / f"{release_name}_combined_release_notes.md"
        with open(combined_file, 'w', encoding='utf-8') as f:
            f.write(f"# {release_name} - Combined Release Notes\n\n")
            f.write(f"*Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n\n")
            f.write(notes)
    
    def _generate_summary(self, release_name: str, output_dir: Path, total_repos: int, successful_repos: int):
        """Generate a summary of the release notes generation process."""
        summary_file = output_dir / "generation_summary.txt"
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write(f"Release Notes Generation Summary\n")
            f.write("=" * 40 + "\n\n")
            f.write(f"Release Name: {release_name}\n")
            f.write(f"Generation Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total Repositories: {total_repos}\n")
            f.write(f"Successfully Processed: {successful_repos}\n")
            f.write(f"Success Rate: {(successful_repos/total_repos)*100:.1f}%\n\n")
            
            f.write("Generated Files:\n")
            f.write(f"- Raw git logs: raw_logs/\n")
            f.write(f"- Individual notes: individual_notes/\n")
            f.write(f"- Combined notes: {release_name}_combined_release_notes.md\n")