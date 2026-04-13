"""
Environment configuration and validation for FitStake Backend
"""

import os
from typing import Optional

class ConfigError(Exception):
    """Raised when configuration is invalid"""
    pass


class Config:
    """Load and validate environment variables"""
    
    @staticmethod
    def get_required(key: str, description: str = "") -> str:
        """Get required environment variable, raise error if missing"""
        value = os.getenv(key, "").strip()
        if not value:
            desc_msg = f": {description}" if description else ""
            raise ConfigError(
                f"Missing required environment variable: {key}{desc_msg}\n"
                f"Please set {key} in your .env file or system environment."
            )
        return value
    
    @staticmethod
    def get_optional(key: str, default: str = "") -> str:
        """Get optional environment variable with default fallback"""
        return os.getenv(key, default).strip()
    
    @staticmethod
    def validate_all() -> None:
        """Validate all required environment variables on startup"""
        missing = []
        
        # Strava API Credentials
        try:
            Config.get_required("STRAVA_CLIENT_ID", "Strava OAuth Client ID")
        except ConfigError as e:
            missing.append(str(e))
        
        try:
            Config.get_required("STRAVA_CLIENT_SECRET", "Strava OAuth Client Secret")
        except ConfigError as e:
            missing.append(str(e))
        
        # Algorand Configuration
        try:
            Config.get_required("ALGORAND_NODE_URL", "Algorand node URL (e.g., https://testnet-api.algonode.cloud)")
        except ConfigError as e:
            missing.append(str(e))
        
        try:
            Config.get_required("ORACLE_MNEMONIC", "Oracle account mnemonic for signing transactions")
        except ConfigError as e:
            missing.append(str(e))
        
        # Smart Contract App ID
        try:
            stake_contract_id = Config.get_required("STAKE_CONTRACT_APP_ID", "Deployed stake contract app ID")
            # Validate it's a number
            int(stake_contract_id)
        except ValueError:
            missing.append("STAKE_CONTRACT_APP_ID must be a valid integer")
        except ConfigError as e:
            missing.append(str(e))
        
        # MongoDB
        # MongoDB is optional if MONGODB_URI is not set, default to local
        
        # Scheduler token
        try:
            Config.get_required("CRON_INTERNAL_TOKEN", "Internal token for scheduled verification requests")
        except ConfigError as e:
            missing.append(str(e))
        
        if missing:
            error_message = "Configuration validation failed:\n\n" + "\n\n".join(missing)
            raise ConfigError(error_message)
    
    # Computed properties
    @staticmethod
    def strava_client_id() -> str:
        return Config.get_required("STRAVA_CLIENT_ID")
    
    @staticmethod
    def strava_client_secret() -> str:
        return Config.get_required("STRAVA_CLIENT_SECRET")
    
    @staticmethod
    def strava_redirect_uri() -> str:
        return Config.get_optional("STRAVA_REDIRECT_URI", "http://localhost:8000/strava/callback")
    
    @staticmethod
    def frontend_url() -> str:
        return Config.get_optional("FRONTEND_URL", "http://localhost:3000")
    
    @staticmethod
    def mongodb_uri() -> str:
        return Config.get_optional("MONGODB_URI", "mongodb://localhost:27017/fitstake")
    
    @staticmethod
    def algorand_node_url() -> str:
        return Config.get_required("ALGORAND_NODE_URL")
    
    @staticmethod
    def algorand_node_token() -> str:
        return Config.get_optional("ALGORAND_NODE_TOKEN", "")
    
    @staticmethod
    def oracle_mnemonic() -> str:
        return Config.get_required("ORACLE_MNEMONIC")
    
    @staticmethod
    def stake_contract_app_id() -> int:
        return int(Config.get_required("STAKE_CONTRACT_APP_ID"))
    
    @staticmethod
    def cron_internal_token() -> str:
        return Config.get_required("CRON_INTERNAL_TOKEN")
    
    @staticmethod
    def scheduler_api_base_url() -> str:
        return Config.get_optional("SCHEDULER_API_BASE_URL", "http://localhost:8000").rstrip("/")
    
    @staticmethod
    def run_scheduler_on_startup() -> bool:
        return Config.get_optional("RUN_SCHEDULER_ON_STARTUP", "false").lower() == "true"
    
    @staticmethod
    def port() -> int:
        return int(Config.get_optional("PORT", "8000"))
