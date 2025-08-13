import logging
from typing import List, Dict, Optional
import tiktoken


class DiffSummarizer:
    """Summarizes git diffs for inclusion in release notes prompts."""
    
    def __init__(self, max_tokens_per_diff: int = 8000, max_tokens_total: int = 30000):
        self.max_tokens_per_diff = max_tokens_per_diff
        self.max_tokens_total = max_tokens_total
        self.logger = logging.getLogger(__name__)
        
        # Initialize tokenizer for accurate token counting
        try:
            self.encoder = tiktoken.get_encoding("cl100k_base")
        except:
            self.logger.warning("Could not load tiktoken, using character-based estimation")
            self.encoder = None
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text, fallback to character estimation if tiktoken unavailable."""
        if self.encoder:
            return len(self.encoder.encode(text))
        else:
            # Rough estimation: 1 token ≈ 4 characters
            return len(text) // 4
    
    def summarize_commits_with_diffs(self, commits_data: List[Dict]) -> List[Dict]:
        """Process commits and create summaries including diff information."""
        summarized_commits = []
        total_tokens = 0
        
        for commit in commits_data:
            if total_tokens >= self.max_tokens_total:
                self.logger.warning(f"Reached total token limit, stopping at commit {commit['hash']}")
                break
            
            commit_summary = {
                'hash': commit['hash'],
                'author': commit['author'],
                'date': commit['date'],
                'subject': commit['subject'],
                'body': commit['body'],
                'diff_summary': self._create_diff_summary(commit)
            }
            
            # Count tokens for this commit
            commit_text = f"{commit_summary['subject']}\n{commit_summary['body']}\n{commit_summary['diff_summary']}"
            commit_tokens = self.count_tokens(commit_text)
            
            if total_tokens + commit_tokens <= self.max_tokens_total:
                summarized_commits.append(commit_summary)
                total_tokens += commit_tokens
            else:
                self.logger.warning(f"Skipping commit {commit['hash']} due to token limit")
                
        return summarized_commits
    
    def _create_diff_summary(self, commit: Dict) -> str:
        """Create a summary of the diff for a single commit."""
        diff_size = commit.get('diff_size', 0)
        files_changed = commit.get('files_changed', [])
        
        if not files_changed:
            return "No file changes recorded."
        
        # Check if diff is small enough to include detailed analysis
        if diff_size < self.max_tokens_per_diff * 4:  # Rough char to token conversion
            return self._create_detailed_diff_summary(files_changed)
        else:
            return self._create_condensed_diff_summary(files_changed)
    
    def _create_detailed_diff_summary(self, files_changed: List[Dict]) -> str:
        """Create a detailed summary when diff is small enough."""
        summary_parts = []
        summary_parts.append(f"Changed {len(files_changed)} file(s):")
        
        for file_info in files_changed:
            path = file_info['path']
            insertions = file_info.get('insertions', 0)
            deletions = file_info.get('deletions', 0)
            change_type = file_info.get('change_type', 'M')
            
            # Create file summary
            file_summary = f"\n- {self._format_change_type(change_type)} {path} (+{insertions}/-{deletions})"
            
            # Add key changes from diff if available
            key_changes = self._extract_key_changes(file_info.get('diff', ''))
            if key_changes:
                file_summary += f"\n  Key changes: {key_changes}"
            
            summary_parts.append(file_summary)
        
        return '\n'.join(summary_parts)
    
    def _create_condensed_diff_summary(self, files_changed: List[Dict]) -> str:
        """Create a condensed summary for large diffs."""
        summary_parts = []
        summary_parts.append(f"Changed {len(files_changed)} file(s):")
        
        # Group files by directory
        by_directory = {}
        for file_info in files_changed:
            path = file_info['path']
            directory = '/'.join(path.split('/')[:-1]) if '/' in path else '.'
            
            if directory not in by_directory:
                by_directory[directory] = {
                    'files': [],
                    'insertions': 0,
                    'deletions': 0
                }
            
            by_directory[directory]['files'].append(path.split('/')[-1])
            by_directory[directory]['insertions'] += file_info.get('insertions', 0)
            by_directory[directory]['deletions'] += file_info.get('deletions', 0)
        
        # Summarize by directory
        for directory, info in by_directory.items():
            dir_name = directory if directory != '.' else 'root'
            summary_parts.append(
                f"\n- {dir_name}: {len(info['files'])} files "
                f"(+{info['insertions']}/-{info['deletions']})"
            )
            
            # List first few files as examples
            if len(info['files']) <= 3:
                summary_parts.append(f"  Files: {', '.join(info['files'])}")
            else:
                summary_parts.append(f"  Files: {', '.join(info['files'][:3])}, and {len(info['files']) - 3} more")
        
        return '\n'.join(summary_parts)
    
    def _extract_key_changes(self, diff_text: str) -> str:
        """Extract key changes from diff text, focusing on meaningful content."""
        if not diff_text:
            return ""
        
        key_changes = []
        lines = diff_text.split('\n')
        
        # Look for function/method definitions, class definitions, important comments
        for line in lines:
            line = line.strip()
            
            # Skip diff metadata
            if line.startswith('+++') or line.startswith('---') or line.startswith('@@'):
                continue
            
            # Look for added functions/methods/classes
            if line.startswith('+'):
                content = line[1:].strip()
                
                # Check for function/method definitions (various languages)
                if any(keyword in content for keyword in ['def ', 'function ', 'func ', 'class ', 'interface ', 'struct ']):
                    # Extract the definition name
                    key_changes.append(self._extract_definition_name(content))
                    
                # Check for meaningful comments
                elif any(marker in content for marker in ['TODO', 'FIXME', 'NOTE', 'IMPORTANT', 'WARNING']):
                    if len(content) < 100:  # Only include short comments
                        key_changes.append(f"Comment: {content}")
            
            # Look for removed functions/methods/classes  
            elif line.startswith('-'):
                content = line[1:].strip()
                if any(keyword in content for keyword in ['def ', 'function ', 'func ', 'class ']):
                    key_changes.append(f"Removed: {self._extract_definition_name(content)}")
        
        # Limit the number of key changes to avoid overwhelming the summary
        if len(key_changes) > 5:
            key_changes = key_changes[:5] + [f"...and {len(key_changes) - 5} more changes"]
        
        return '; '.join(key_changes) if key_changes else ""
    
    def _extract_definition_name(self, line: str) -> str:
        """Extract function/class name from a definition line."""
        # Simple extraction - can be enhanced for specific languages
        for keyword in ['def ', 'function ', 'func ', 'class ', 'interface ', 'struct ']:
            if keyword in line:
                parts = line.split(keyword)
                if len(parts) > 1:
                    # Extract name (usually the next word)
                    name_part = parts[1].split('(')[0].split(':')[0].split('{')[0].strip()
                    return f"{keyword.strip()} {name_part}"
        return line[:50]  # Fallback to first 50 chars
    
    def _format_change_type(self, change_type: str) -> str:
        """Format git change type to human-readable format."""
        change_map = {
            'A': 'Added',
            'D': 'Deleted',
            'M': 'Modified',
            'R': 'Renamed',
            'C': 'Copied',
            'T': 'Type changed'
        }
        return change_map.get(change_type, 'Changed')
    
    def create_prompt_with_diffs(self, repo_name: str, commits_data: List[Dict], base_prompt: str) -> str:
        """Create an enhanced prompt that includes diff summaries."""
        summarized_commits = self.summarize_commits_with_diffs(commits_data)
        
        # Build the enhanced commit log with diff summaries
        enhanced_log = []
        enhanced_log.append(f"Repository: {repo_name}")
        enhanced_log.append("=" * 60)
        
        for commit in summarized_commits:
            enhanced_log.append(f"\nCommit: {commit['hash']} - {commit['author']} ({commit['date']})")
            enhanced_log.append(f"Subject: {commit['subject']}")
            
            if commit['body'] and commit['body'] != commit['subject']:
                enhanced_log.append(f"Message:\n{commit['body']}")
            
            if commit['diff_summary']:
                enhanced_log.append(f"\nChanges Summary:\n{commit['diff_summary']}")
            
            enhanced_log.append("-" * 40)
        
        # Combine with base prompt
        enhanced_prompt = base_prompt.replace('{git_log}', '\n'.join(enhanced_log))
        enhanced_prompt = enhanced_prompt.replace('{repo_name}', repo_name)
        
        return enhanced_prompt