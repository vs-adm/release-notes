import os
import logging
from typing import List, Dict, Optional
from git import Repo, GitCommandError
from pathlib import Path


class GitLogCollector:
    """Collects git logs from multiple repositories."""
    
    def __init__(self, root_path: str, repos: List[str], main_branch: str = "main", dev_branch: str = "dev"):
        self.root_path = Path(root_path)
        self.repos = repos
        self.main_branch = main_branch  # Can be branch, tag, commit hash, or any git reference
        self.dev_branch = dev_branch    # Can be branch, tag, commit hash, or any git reference
        self.logger = logging.getLogger(__name__)
    
    def collect_all_logs(self) -> Dict[str, str]:
        """Collect git logs from all configured repositories."""
        logs = {}
        
        for repo_name in self.repos:
            try:
                log = self.collect_repo_log(repo_name)
                if log:
                    logs[repo_name] = log
                    self.logger.info(f"Collected log for {repo_name}")
                else:
                    self.logger.warning(f"No commits found for {repo_name}")
            except Exception as e:
                self.logger.error(f"Failed to collect log for {repo_name}: {e}")
                
        return logs
    
    def collect_repo_log(self, repo_name: str) -> Optional[str]:
        """Collect git log for a single repository between two git references (branches, tags, commits, etc.)."""
        repo_path = self.root_path / repo_name
        
        if not repo_path.exists():
            self.logger.error(f"Repository path does not exist: {repo_path}")
            return None
            
        if not (repo_path / ".git").exists():
            self.logger.error(f"Not a git repository: {repo_path}")
            return None
            
        try:
            repo = Repo(str(repo_path))
            
            # Ensure we have the latest changes
            if not repo.bare:
                try:
                    repo.git.fetch()
                except GitCommandError as e:
                    self.logger.warning(f"Could not fetch latest changes for {repo_name}: {e}")
            
            # Check if git references exist (branches, tags, commits, etc.)
            if not self._ref_exists(repo, self.main_branch):
                self.logger.error(f"Git reference '{self.main_branch}' does not exist in {repo_name}")
                return None
                
            if not self._ref_exists(repo, self.dev_branch):
                self.logger.error(f"Git reference '{self.dev_branch}' does not exist in {repo_name}")
                return None
            
            # Get commits that are in dev_branch but not in main_branch
            try:
                # Format: --pretty=format for detailed commit formatting with full messages
                log_format = "--pretty=format:%h - %an (%ae), %ar:%n%n%s%n%n%b%n" + "="*60
                commit_range = f"{self.main_branch}..{self.dev_branch}"
                
                log_output = repo.git.log(commit_range, log_format)
                
                if not log_output.strip():
                    self.logger.info(f"No new commits in {self.dev_branch} compared to {self.main_branch} for {repo_name}")
                    return None
                    
                return log_output
                
            except GitCommandError as e:
                self.logger.error(f"Failed to get git log for {repo_name}: {e}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error processing repository {repo_name}: {e}")
            return None
    
    def _ref_exists(self, repo: Repo, ref_name: str) -> bool:
        """Check if a git reference (branch, tag, commit) exists in the repository."""
        try:
            # Try to resolve the reference directly
            # This works for branches, tags, commit hashes, and other git refs
            try:
                repo.commit(ref_name)
                return True
            except:
                pass
            
            # Check local branches
            for branch in repo.branches:
                if branch.name == ref_name:
                    return True
            
            # Check remote branches
            for remote in repo.remotes:
                for ref in remote.refs:
                    if ref.name.endswith(f"/{ref_name}"):
                        return True
            
            # Check tags
            for tag in repo.tags:
                if tag.name == ref_name:
                    return True
                        
            return False
        except Exception:
            return False
    
