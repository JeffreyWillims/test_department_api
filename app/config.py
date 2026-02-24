from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings managed by Pydantic.

    It reads configuration from environment variables (highest priority)
    or a .env file. This approach adheres to the 12-Factor App methodology,
    separating config from code and ensuring security for sensitive data
    like database credentials.
    """

    # Database connection string.
    # Format: postgresql+asyncpg://user:password@host:port/dbname
    # The default value is provided for local development convenience.
    # In production, this MUST be overridden by an environment variable.
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/department_db"

    # Configuration for Pydantic Settings
    # env_file: Path to the .env file (useful for local dev)
    # env_file_encoding: Encoding of the .env file
    # extra: "ignore" allows extra variables in .env without raising validation errors
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


# Singleton instance of settings to be imported across the app
settings = Settings()