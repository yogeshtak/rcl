from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Azure OpenAI
    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_api_version: str = "2024-08-01-preview"

    # Per-role deployments
    router_model_deployment: str = "gpt-4o"
    router_temperature: float = 0.0
    clarifier_model_deployment: str = "gpt-4o-mini"
    clarifier_temperature: float = 0.2
    domain_agent_model_deployment: str = "gpt-4o"
    domain_agent_temperature: float = 0.0
    synthesizer_model_deployment: str = "gpt-4o"
    synthesizer_temperature: float = 0.1
    memory_writer_model_deployment: str = "gpt-4o-mini"
    memory_writer_temperature: float = 0.0

    # Safety controls
    max_synthesis_retries: int = 2
    max_sql_rows_returned: int = 1000
    sql_timeout_seconds: int = 30
    max_clarification_rounds: int = 2

    # Data source
    database_url: str = "sqlite:///../shipment_data.db"

    # LangGraph checkpointer
    checkpointer_sqlite_path: str = "./checkpoints.sqlite"

    # Langfuse
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"
    langfuse_enabled: bool = False
    langfuse_environment: str = "dev"

    def is_azure_configured(self) -> bool:
        return bool(self.azure_openai_api_key and self.azure_openai_endpoint)


settings = Settings()
