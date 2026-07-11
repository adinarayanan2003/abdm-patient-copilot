from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openai_base_url: str = ""
    openai_api_key: str = ""
    openai_model_text: str = "gpt-4o"
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_api_version: str = "2025-04-01-preview"
    azure_openai_deployment_text: str = ""

    bhashini_user_id: str = ""
    bhashini_api_key: str = ""
    bhashini_pipeline_id: str = "643930aa521a4b1ba0f4c41d"

    sarvam_api_key: str = ""

    abdm_sandbox_base_url: str = "https://sandbox.abdm.gov.in"
    abdm_gateway_client_id: str = ""
    abdm_gateway_client_secret: str = ""

    whatsapp_phone_number_id: str = ""
    whatsapp_access_token: str = ""
    whatsapp_verify_token: str = "abdm_copilot_verify_token"

    chroma_persist_path: str = "./chroma_data"
    redis_url: str = "redis://localhost:6379/0"
    database_url: str = "sqlite:///./copilot.db"

    demo_mode: bool = True
    frontend_origin: str = "http://localhost:3000"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def resolved_openai_base_url(self) -> str:
        if self.openai_base_url:
            return self.openai_base_url.rstrip("/") + "/"
        if self.azure_openai_endpoint:
            return self.azure_openai_endpoint.rstrip("/") + "/openai/v1/"
        return ""

    @property
    def resolved_openai_api_key(self) -> str:
        return self.openai_api_key or self.azure_openai_api_key

    @property
    def text_model(self) -> str:
        return self.openai_model_text or self.azure_openai_deployment_text or "gpt-4o"

    @property
    def llm_ready(self) -> bool:
        return bool(self.resolved_openai_base_url and self.resolved_openai_api_key and self.text_model)

    @property
    def bhashini_ready(self) -> bool:
        return bool(self.bhashini_user_id and self.bhashini_api_key)

    @property
    def sarvam_ready(self) -> bool:
        return bool(self.sarvam_api_key)

    @property
    def language_ready(self) -> bool:
        return self.bhashini_ready or self.sarvam_ready

    @property
    def abdm_ready(self) -> bool:
        return bool(self.abdm_gateway_client_id and self.abdm_gateway_client_secret)


@lru_cache
def get_settings() -> Settings:
    return Settings()
