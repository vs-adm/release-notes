#!/usr/bin/env python
"""Test script to verify diff integration works correctly."""

import sys
import logging
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from git_collector import GitLogCollector
from diff_summarizer import DiffSummarizer

def test_diff_collection():
    """Test that diff collection works for a repository."""
    logging.basicConfig(level=logging.INFO)
    
    # Initialize collector with test config
    # Test by comparing the initial commit with HEAD to see all changes
    collector = GitLogCollector(
        root_path="/Users/shade/Documents/workspace/rails/coursalytics",
        repos=["release-notes"],  # Test with this repo itself
        main_branch="7f614b0",  # Initial commit
        dev_branch="HEAD"  # Current state
    )
    
    print("Testing diff collection...")
    print("-" * 60)
    
    # Collect logs with diffs
    result = collector.collect_repo_log_with_diffs("release-notes")
    
    if result:
        print(f"✓ Successfully collected git data")
        print(f"  - Log length: {len(result['log'])} characters")
        print(f"  - Commits with diffs: {len(result['commits_with_diffs'])}")
        
        # Test diff summarization
        summarizer = DiffSummarizer()
        
        for i, commit in enumerate(result['commits_with_diffs'][:3]):  # Show first 3
            print(f"\n  Commit {i+1}:")
            print(f"    - Hash: {commit['hash']}")
            print(f"    - Subject: {commit['subject']}")
            print(f"    - Files changed: {len(commit['files_changed'])}")
            print(f"    - Diff size: {commit['diff_size']} chars")
            
            # Test summarization
            summary = summarizer._create_diff_summary(commit)
            print(f"    - Summary preview: {summary[:200]}...")
        
        # Test full prompt creation
        print("\n\nTesting prompt creation with diffs...")
        print("-" * 60)
        
        test_prompt = "Generate release notes for {repo_name}:\n{git_log}"
        enhanced_prompt = summarizer.create_prompt_with_diffs(
            "release-notes",
            result['commits_with_diffs'],
            test_prompt
        )
        
        print(f"✓ Enhanced prompt created")
        print(f"  - Original prompt length: {len(test_prompt)}")
        print(f"  - Enhanced prompt length: {len(enhanced_prompt)}")
        print(f"  - Token count estimate: {summarizer.count_tokens(enhanced_prompt)}")
        
        return True
    else:
        print("✗ No data collected (this might be normal if no commits between branches)")
        return False

if __name__ == "__main__":
    success = test_diff_collection()
    sys.exit(0 if success else 1)