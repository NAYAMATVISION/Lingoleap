from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./lingoleap.db"
    dev_tools: bool = False
    llm_api_key: str = ""
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    llm_model: str = "gemini-3.8-flash"
    cors_origins: str = "http://localhost:3000"
    heart_regen_seconds: int = 4 * 3600
    match_mistakes_per_heart: int = 3
    session_secret: str = "dev-secret-change-me"
    auth_required: bool = False      # True on a public deploy: every API call needs a logged-in account
    cookie_secure: bool = False      # True when served over https
    session_days: int = 30
    app_url: str = "http://localhost:3000"   # public address of the website: used in password-reset links
    reset_minutes: int = 60
    demo_account: bool = False                # True on the public demo: a shared login that is re-created on every boot
    demo_username: str = "demo"
    demo_password: str = "demo1234"           # public on purpose: it is shown on the login screen
    repo_url: str = ""                        # link to the README, shown on the login screen
    smtp_host: str = ""                       # empty = emails are only written to the log (local dev)
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    mail_from: str = "LingoLeap <no-reply@localhost>"


settings = Settings()
