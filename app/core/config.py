from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    project_name: str = "AWS Stock AI Agent"
    
    # AWS configuration
    aws_region: str = "us-east-1"
    
    # AWS Cognito 
    cognito_user_pool_id: str = ""
    cognito_client_id: str = ""
    
    # Langfuse configuration
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://us.cloud.langfuse.com" # Default to US Region
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
