import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

class Config:
    PROJECT_ROOT = Path(__file__).parent.parent.absolute()
    CASES_DIR = PROJECT_ROOT / "cases"
    
    # API Keys
    SHODAN_API_KEY = os.getenv("SHODAN_API_KEY", "")
    WIGLE_API_KEY = os.getenv("WIGLE_API_KEY", "")
    HIBP_API_KEY = os.getenv("HIBP_API_KEY", "")

    # SMTP / Reporting
    SMTP_SERVER = os.getenv("SMTP_SERVER", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587") or 587)
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASS = os.getenv("SMTP_PASS", "")
    REPORT_FROM = os.getenv("REPORT_FROM", "kernel-cli@example.local")
    REPORT_TO = os.getenv("REPORT_TO", "")

    # Proxy / networking
    PROXY_URL = os.getenv("PROXY_URL", "")
    HTTP_PROXY = os.getenv("HTTP_PROXY", PROXY_URL)
    HTTPS_PROXY = os.getenv("HTTPS_PROXY", PROXY_URL)
    ALL_PROXY = os.getenv("ALL_PROXY", PROXY_URL)
    SOCKS_PROXY = os.getenv("SOCKS_PROXY", "")
    PROXY_LIST = os.getenv("PROXY_LIST", "")  # Comma-separated proxy chain
    PROXY_CHAIN = os.getenv("PROXY_CHAIN", "false").lower() == "true"  # Enable proxy chaining
    USER_AGENT = os.getenv("USER_AGENT", "kernel-cli/1.0")
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "10") or 10)
    
    # SSL/TLS
    SSL_VERIFY = os.getenv("SSL_VERIFY", "false").lower() == "true"
    SSL_CERT_PATH = os.getenv("SSL_CERT_PATH", "")
    
    # API Keys & Services
    VULNERS_API_KEY = os.getenv("VULNERS_API_KEY", "")
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")

    # State
    ACTIVE_CASE = None
    CASE_LOG_FILE = None
    SUMMARY_REPORT = []

    @classmethod
    def init_dirs(cls):
        if not cls.CASES_DIR.exists():
            os.makedirs(cls.CASES_DIR, exist_ok=True)

# Initialize
Config.init_dirs()
