"""
Application Configuration Manager

Loads config from multiple sources (defaults, file, environment)
and merges them with proper precedence.
"""

import json
import os


DEFAULT_CONFIG = {
    "app_name": "MyApp",
    "version": "1.0.0",
    "database": {
        "host": "localhost",
        "port": 5432,
    },
    "logging": {
        "level": "INFO",
        "format": "%(asctime)s - %(message)s",
    },
}


def load_config_from_file(filepath):
    """Load config from a JSON file."""
    if os.path.exists(filepath):
        with open(filepath, "r") as f:
            return json.load(f)
    return {}


def merge_configs(base, override):
    """Deep merge two config dictionaries. Override takes precedence."""
    merged = base.copy()
    for key, value in override.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = merge_configs(merged[key], value)
        else:
            merged[key] = value
    return merged


def get_database_url(config):
    """Build database connection URL from config."""
    db = config["database"]
    # BUG: Assumes 'username' and 'password' keys exist, but they're not in defaults
    return f"postgresql://{db['username']}:{db['password']}@{db['host']}:{db['port']}/mydb"


def get_log_config(config):
    """Extract logging configuration."""
    log = config["logging"]
    return {
        "level": log["level"],
        "format": log["format"],
        "file": log.get("file", "app.log"),
    }


def initialize_app(config_path=None):
    """Initialize application with merged configuration."""
    config = DEFAULT_CONFIG.copy()

    if config_path:
        file_config = load_config_from_file(config_path)
        config = merge_configs(config, file_config)

    # Apply environment variable overrides
    env_db_host = os.environ.get("DB_HOST")
    if env_db_host:
        config["database"]["host"] = env_db_host

    db_url = get_database_url(config)
    log_config = get_log_config(config)

    return {
        "config": config,
        "database_url": db_url,
        "log_config": log_config,
    }


def main():
    print("Initializing application...")
    result = initialize_app()
    print(f"App: {result['config']['app_name']} v{result['config']['version']}")
    print(f"Database URL: {result['database_url']}")
    print(f"Log level: {result['log_config']['level']}")


if __name__ == "__main__":
    main()
