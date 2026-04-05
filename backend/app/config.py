from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://postgres:postgres@localhost:5432/remote_land_finder"
    ors_api_key: str = ""
    ors_base_url: str = "https://api.openrouteservice.org"
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:5174", "http://localhost:5175", "http://localhost:5176"]

    class Config:
        env_file = ".env"


settings = Settings()
