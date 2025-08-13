import os
import logging
from typing import List, Dict, Optional, Tuple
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
    
    def collect_all_logs(self) -> Dict[str, Dict[str, any]]:
        """Collect git logs and diffs from all configured repositories."""
        logs = {}
        
        for repo_name in self.repos:
            try:
                result = self.collect_repo_log_with_diffs(repo_name)
                if result:
                    logs[repo_name] = result
                    self.logger.info(f"Collected log and diffs for {repo_name}")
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
    
    def collect_repo_log_with_diffs(self, repo_name: str) -> Optional[Dict[str, any]]:
        """Collect git log with diffs for a single repository."""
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
            
            # Check if git references exist
            if not self._ref_exists(repo, self.main_branch):
                self.logger.error(f"Git reference '{self.main_branch}' does not exist in {repo_name}")
                return None
                
            if not self._ref_exists(repo, self.dev_branch):
                self.logger.error(f"Git reference '{self.dev_branch}' does not exist in {repo_name}")
                return None
            
            # Get commits that are in dev_branch but not in main_branch
            commit_range = f"{self.main_branch}..{self.dev_branch}"
            
            # Get basic log
            log_format = "--pretty=format:%h - %an (%ae), %ar:%n%n%s%n%n%b%n" + "="*60
            log_output = repo.git.log(commit_range, log_format)
            
            if not log_output.strip():
                self.logger.info(f"No new commits in {self.dev_branch} compared to {self.main_branch} for {repo_name}")
                return None
            
            # Collect detailed commit information with diffs
            commits_with_diffs = self._collect_commits_with_diffs(repo, commit_range)
            
            return {
                'log': log_output,
                'commits_with_diffs': commits_with_diffs
            }
            
        except Exception as e:
            self.logger.error(f"Error processing repository {repo_name}: {e}")
            return None
    
    def _collect_commits_with_diffs(self, repo: Repo, commit_range: str) -> List[Dict[str, any]]:
        """Collect individual commits with their diffs."""
        commits_data = []
        
        try:
            # Get list of commit hashes
            commit_hashes = repo.git.rev_list(commit_range).strip().split('\n')
            
            for commit_hash in commit_hashes:
                if not commit_hash:
                    continue
                    
                try:
                    commit = repo.commit(commit_hash)
                    
                    # Get commit metadata
                    commit_info = {
                        'hash': commit.hexsha[:8],
                        'author': commit.author.name,
                        'email': commit.author.email,
                        'date': commit.committed_datetime.isoformat(),
                        'subject': commit.summary,
                        'body': commit.message.strip(),
                        'files_changed': [],
                        'diff_size': 0
                    }
                    
                    # Get diff statistics and content
                    parent = commit.parents[0] if commit.parents else None
                    if parent:
                        diff_index = parent.diff(commit)
                        
                        # Collect file changes and diffs
                        for diff_item in diff_index:
                            file_info = {
                                'path': diff_item.a_path or diff_item.b_path,
                                'change_type': diff_item.change_type,
                                'insertions': 0,
                                'deletions': 0,
                                'diff': ''
                            }
                            
                            # Get detailed diff for this file
                            try:
                                diff_text = repo.git.diff(f"{parent.hexsha}..{commit.hexsha}", "--", diff_item.a_path or diff_item.b_path)
                                file_info['diff'] = diff_text
                                
                                # Count insertions and deletions
                                for line in diff_text.split('\n'):
                                    if line.startswith('+') and not line.startswith('+++'):
                                        file_info['insertions'] += 1
                                    elif line.startswith('-') and not line.startswith('---'):
                                        file_info['deletions'] += 1
                                
                                commit_info['diff_size'] += len(diff_text)
                            except Exception as e:
                                self.logger.warning(f"Could not get diff for file {file_info['path']}: {e}")
                            
                            commit_info['files_changed'].append(file_info)
                    
                    commits_data.append(commit_info)
                    
                except Exception as e:
                    self.logger.warning(f"Could not process commit {commit_hash}: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error collecting commits with diffs: {e}")
            
        return commits_data
