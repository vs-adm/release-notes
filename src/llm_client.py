import requests
import json
import logging
import re
from typing import Optional, Dict, Any


class LMStudioClient:
    """Client for interacting with LM Studio API (OpenAI compatible)."""
    
    def __init__(self, endpoint: str, model: str = "local-model", max_tokens: int = 2000, temperature: float = 0.7):
        self.endpoint = endpoint.rstrip('/')
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.logger = logging.getLogger(__name__)
        
        # Ensure endpoint has the correct path for OpenAI compatibility
        if not self.endpoint.endswith('/v1'):
            self.endpoint += '/v1'
    
    def _clean_response(self, text: str) -> str:
        """Remove <think>...</think> blocks from LLM response."""
        # Remove thinking blocks (case-insensitive, multiline)
        cleaned = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL | re.IGNORECASE)
        
        # Clean up extra whitespace that might be left behind
        cleaned = re.sub(r'\n\s*\n\s*\n', '\n\n', cleaned)  # Replace multiple newlines with double newlines
        cleaned = cleaned.strip()
        
        return cleaned
    
    def generate_release_notes(self, git_log: str, prompt_template: str, repo_name: str = "") -> Optional[str]:
        """Generate release notes from git log using the LM Studio API."""
        try:
            # Format the prompt with the git log and repository name
            prompt = prompt_template.format(git_log=git_log, repo_name=repo_name)
            
            # Prepare the request payload (OpenAI compatible)
            payload = {
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "max_tokens": self.max_tokens,
                "temperature": self.temperature,
                "stream": False
            }
            
            # Make the API request
            response = requests.post(
                f"{self.endpoint}/chat/completions",
                headers={
                    "Content-Type": "application/json"
                },
                json=payload,
                timeout=120  # 2 minute timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # Extract the generated text
                if 'choices' in result and len(result['choices']) > 0:
                    generated_text = result['choices'][0]['message']['content']
                    cleaned_text = self._clean_response(generated_text)
                    return cleaned_text
                else:
                    self.logger.error("No choices in API response")
                    return None
                    
            else:
                self.logger.error(f"API request failed: {response.status_code} - {response.text}")
                return None
                
        except requests.exceptions.Timeout:
            self.logger.error("API request timed out")
            return None
        except requests.exceptions.ConnectionError:
            self.logger.error("Could not connect to LM Studio API. Is LM Studio running?")
            return None
        except Exception as e:
            self.logger.error(f"Error generating release notes: {e}")
            return None
    
    def combine_release_notes(self, individual_notes: Dict[str, str], prompt_template: str, release_name: str = "", current_date: str = "") -> Optional[str]:
        """Combine multiple release notes into a single document."""
        try:
            # Format individual notes for the prompt
            notes_text = ""
            for repo_name, notes in individual_notes.items():
                notes_text += f"## {repo_name}\n\n{notes}\n\n"
            
            # Format the prompt
            prompt = prompt_template.format(individual_notes=notes_text, release_name=release_name, current_date=current_date)
            
            # Prepare the request payload
            payload = {
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "max_tokens": self.max_tokens * 2,  # Double the tokens for combination
                "temperature": self.temperature,
                "stream": False
            }
            
            # Make the API request
            response = requests.post(
                f"{self.endpoint}/chat/completions",
                headers={
                    "Content-Type": "application/json"
                },
                json=payload,
                timeout=180  # 3 minute timeout for longer content
            )
            
            if response.status_code == 200:
                result = response.json()
                
                if 'choices' in result and len(result['choices']) > 0:
                    generated_text = result['choices'][0]['message']['content']
                    cleaned_text = self._clean_response(generated_text)
                    return cleaned_text
                else:
                    self.logger.error("No choices in API response")
                    return None
                    
            else:
                self.logger.error(f"API request failed: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error combining release notes: {e}")
            return None
    
    def test_connection(self) -> bool:
        """Test if the LM Studio API is accessible."""
        try:
            response = requests.get(f"{self.endpoint}/models", timeout=10)
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Connection test failed: {e}")
            return False