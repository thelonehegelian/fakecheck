"""
Configuration management for FakeCheck API.
"""

import os
from typing import Annotated, List, Optional, Union
from pydantic import AliasChoices, Field, validator, model_validator
from pydantic_settings import BaseSettings, NoDecode

VALID_VANE_SOURCES = ["web", "academic", "discussions"]
VALID_VANE_OPTIMIZATION_MODES = ["speed", "balanced", "quality"]

# Perplexica (Vane's former name) used a single focus mode. These map the old
# PERPLEXICA_FOCUS_MODE values onto Vane's sources so existing deployments keep working.
LEGACY_FOCUS_MODE_TO_VANE_SOURCE = {
    "webSearch": "web",
    "academicSearch": "academic",
    "redditSearch": "discussions",
    "writingAssistant": "web",
    "wolframAlphaSearch": "web",
    "youtubeSearch": "web",
}


def parse_vane_sources(value: Union[str, List[str]]) -> List[str]:
    """Turn a comma-separated string, a list, or a legacy focus mode into Vane sources."""
    raw_items = value.split(",") if isinstance(value, str) else value
    items = [item.strip() for item in raw_items if item and item.strip()]
    if not items:
        raise ValueError(f"VANE_SOURCES must name at least one of {VALID_VANE_SOURCES}")

    sources: List[str] = []
    for item in items:
        source = LEGACY_FOCUS_MODE_TO_VANE_SOURCE.get(item, item)
        if source not in VALID_VANE_SOURCES:
            raise ValueError(
                f"Invalid Vane source '{item}'. Valid sources: {VALID_VANE_SOURCES}"
            )
        if source not in sources:
            sources.append(source)
    return sources


class Settings(BaseSettings):
    """Application settings with validation."""

    # API Configuration
    app_name: str = Field(default="FakeCheck API", description="Application name")
    app_version: str = Field(default="2.0.0", description="Application version")
    debug: bool = Field(default=False, description="Debug mode")

    # Server Configuration
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")

    # Deployment Configuration
    deployment: Optional[str] = Field(default=None, description="Deployment environment (e.g. hosted)", validation_alias="DEPLOYMENT")

    # External API Keys
    anthropic_api_key: Optional[str] = Field(default=None, description="Anthropic API key", validation_alias="ANTHROPIC_API_KEY")
    perplexity_api_key: Optional[str] = Field(default=None, description="Perplexity API key", validation_alias="PERPLEXITY_API_KEY")
    groq_api_key: Optional[str] = Field(default=None, description="Groq API key", validation_alias="GROQ_API_KEY")
    openrouter_api_key: Optional[str] = Field(default=None, description="OpenRouter API key", validation_alias="OPENROUTER_API_KEY")

    # Reddit Configuration
    reddit_client_id: Optional[str] = Field(default=None, description="Reddit Client ID", validation_alias="REDDIT_CLIENT_ID")
    reddit_client_secret: Optional[str] = Field(default=None, description="Reddit Client Secret", validation_alias="REDDIT_CLIENT_SECRET")
    reddit_user_agent: Optional[str] = Field(default="FakeCheckBot/1.0", description="Reddit User Agent", validation_alias="REDDIT_USER_AGENT")
    reddit_username: Optional[str] = Field(default=None, description="Reddit Username", validation_alias="REDDIT_USERNAME")
    reddit_password: Optional[str] = Field(default=None, description="Reddit Password", validation_alias="REDDIT_PASSWORD")
    reddit_subreddit: str = Field(default="test", description="Subreddit to monitor", validation_alias="REDDIT_SUBREDDIT")

    # LLM Provider Configuration
    llm_provider: str = Field(
        default="openrouter", description="LLM provider to use (openrouter, groq, or anthropic)", validation_alias="LLM_PROVIDER"
    )

    # Model Configuration
    anthropic_model: str = Field(
        default="claude-3-5-haiku-latest", description="Anthropic model to use", validation_alias="ANTHROPIC_MODEL"
    )
    groq_model: str = Field(
        default="llama-3.3-70b-versatile", description="Groq model to use", validation_alias="GROQ_MODEL"
    )
    openrouter_model: str = Field(
        default="google/gemini-3.5-flash", description="OpenRouter model to use", validation_alias="OPENROUTER_MODEL"
    )
    perplexity_model: str = Field(
        default="sonar-pro", description="Perplexity model to use", validation_alias="PERPLEXITY_MODEL"
    )

    # Vane Configuration (open-source AI search engine, formerly Perplexica).
    # PERPLEXICA_* names are still read so existing deployments keep working.
    vane_enabled: bool = Field(
        default=True,
        description="Enable Vane for research",
        validation_alias=AliasChoices("VANE_ENABLED", "PERPLEXICA_ENABLED"),
    )
    vane_endpoint: str = Field(
        default="http://localhost:3000",
        description="Vane API endpoint",
        validation_alias=AliasChoices("VANE_ENDPOINT", "PERPLEXICA_ENDPOINT"),
    )
    vane_sources: Annotated[List[str], NoDecode] = Field(
        default=["web"],
        description=f"Vane search sources, comma-separated ({', '.join(VALID_VANE_SOURCES)})",
        validation_alias=AliasChoices("VANE_SOURCES", "PERPLEXICA_FOCUS_MODE"),
    )
    vane_optimization_mode: str = Field(
        default="balanced",
        description=f"Vane optimization mode ({', '.join(VALID_VANE_OPTIMIZATION_MODES)})",
        validation_alias=AliasChoices("VANE_OPTIMIZATION_MODE", "PERPLEXICA_OPTIMIZATION_MODE"),
    )

    # Research Configuration
    research_fallback_enabled: bool = Field(
        default=True, description="Enable fallback to Perplexity when Vane fails", validation_alias="RESEARCH_FALLBACK_ENABLED"
    )

    # API Configuration
    max_tokens: int = Field(default=4000, description="Max tokens for AI responses")
    request_timeout: int = Field(default=30, description="Request timeout in seconds")

    # CORS Configuration
    cors_origins: Union[List[str], str] = Field(
        default=["http://localhost:3000", "http://localhost:3001"],
        description="Allowed CORS origins",
        validation_alias="CORS_ORIGINS",
    )
    cors_allow_credentials: bool = Field(
        default=True, description="Allow credentials in CORS"
    )

    # Logging Configuration
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format",
    )

    # Rate Limiting
    rate_limit_requests: int = Field(default=100, description="Maximum requests per rate limit window")
    rate_limit_window: int = Field(
        default=60, description="Rate limit window in seconds"
    )

    # Custom Prompts
    base_prompt: Optional[str] = Field(default=None, description="Custom base prompt", validation_alias="BASE_PROMPT")

    @validator("cors_origins", pre=True)
    def parse_cors_origins(cls, v):
        """Parse CORS origins from string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @validator("log_level")
    def validate_log_level(cls, v):
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")
        return v.upper()

    @validator("anthropic_model")
    def validate_anthropic_model(cls, v):
        """Validate Anthropic model name."""
        valid_models = [
            "claude-3-5-haiku-latest",
            "claude-3-5-sonnet-latest",
            "claude-3-opus-latest",
            "claude-3-haiku-20240307",
            "claude-3-sonnet-20240229",
        ]
        if v not in valid_models:
            # Allow custom models, just warn
            print(f"Warning: Using custom Anthropic model: {v}")
        return v

    @validator("perplexity_model")
    def validate_perplexity_model(cls, v):
        """Validate Perplexity model name."""
        valid_models = ["sonar-pro", "sonar", "sonar-reasoning", "sonar-reasoning-pro"]
        if v not in valid_models:
            print(f"Warning: Using custom Perplexity model: {v}")
        return v

    @validator("groq_model")
    def validate_groq_model(cls, v):
        """Validate Groq model name."""
        valid_models = [
            "llama-3.3-70b-versatile",
            "llama-3.1-70b-versatile",
            "llama-3.1-8b-instant",
            "mixtral-8x7b-32768",
            "gemma2-9b-it",
        ]
        if v not in valid_models:
            print(f"Warning: Using custom Groq model: {v}")
        return v

    @validator("llm_provider")
    def validate_llm_provider(cls, v):
        """Validate LLM provider."""
        valid_providers = ["openrouter", "groq", "anthropic"]
        if v.lower() not in valid_providers:
            raise ValueError(f"LLM provider must be one of {valid_providers}")
        return v.lower()

    @validator("vane_sources", pre=True)
    def validate_vane_sources(cls, v):
        """Validate Vane sources and map legacy Perplexica focus modes."""
        return parse_vane_sources(v)

    @validator("vane_optimization_mode")
    def validate_vane_optimization_mode(cls, v):
        """Validate Vane optimization mode."""
        if v not in VALID_VANE_OPTIMIZATION_MODES:
            raise ValueError(
                f"Vane optimization mode must be one of {VALID_VANE_OPTIMIZATION_MODES}, got '{v}'"
            )
        return v

    @model_validator(mode="after")
    def resolve_deployment_settings(self) -> 'Settings':
        """Automatically resolve Vane and fallback settings based on deployment environment."""
        if self.deployment == "hosted":
            self.vane_enabled = True
            self.research_fallback_enabled = False
        return self

    def get_default_base_prompt(self) -> str:
        """Get the default base prompt."""
        return """You are a Fake News Detector. USING THE NEWS and the CONTEXT provided:

1. Rate the claim on a fake news meter, from 1-5 (where 5 is definitely fake)
2. Explain why it is likely to be fake. Give statistics and facts if available
3. Explain why it is possible that it might be true. Give statistics and facts if available
4. Make suggestions for the steps a user should take to further research these claims. 
   Identify specific things they should look for, don't give generic advice. 
   List them from easiest to do to more complex tasks and approximate the time for each task

YOU MUST MAINTAIN AN IMPARTIAL AND FAIR TONE."""

    def get_base_prompt(self) -> str:
        """Get the base prompt (custom or default)."""
        return self.base_prompt or self.get_default_base_prompt()

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "populate_by_name": True,
        "extra": "ignore",
    }


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get the global settings instance."""
    return settings
