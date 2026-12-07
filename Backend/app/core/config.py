from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    MONGO_URI: str = ""
    MONGO_DB: str = "XLMS"
    db_server: Optional[str] = None
    db_database: Optional[str] = None
    db_username: Optional[str] = None
    db_password: Optional[str] = None
    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str
    GOOGLE_REFRESH_TOKEN: str
    GOOGLE_USER_EMAIL: str
    origins: str
    JWT: str

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
