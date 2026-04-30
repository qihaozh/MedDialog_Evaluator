import os
from dotenv import load_dotenv
from openai import OpenAI
from tenacity import retry, wait_exponential, stop_after_attempt
from pydantic import BaseModel

load_dotenv()

class LLMClient:
    def __init__(self, config: dict):
        self.api_key = os.getenv(config.get("api_key_env", "OPENAI_API_KEY"))
        self.base_url = os.getenv(config.get("base_url_env", "OPENAI_BASE_URL"), None)
        self.model = config.get("model", "gpt-3.5-turbo")
        self.temperature = config.get("temperature", 0.0)
        self.max_tokens = config.get("max_tokens", 4096)
        self.timeout = config.get("timeout", 120)
        
        self.client = OpenAI(
            api_key=self.api_key, 
            base_url=self.base_url,
            timeout=self.timeout
        )
    
    @retry(wait=wait_exponential(multiplier=1, min=4, max=20), stop=stop_after_attempt(5))
    def call_llm(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=self.temperature,
            max_tokens=self.max_tokens
        )
        return response.choices[0].message.content