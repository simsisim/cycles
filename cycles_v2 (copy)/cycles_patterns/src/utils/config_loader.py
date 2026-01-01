"""
Configuration loader for cycle analysis dashboard.
Loads and validates settings from config.ini.
"""

import configparser
import os
from pathlib import Path
from typing import Dict, Any


class ConfigLoader:
    """Manages application configuration from config.ini."""
    
    def __init__(self, config_path: str = "config.ini"):
        """
        Initialize configuration loader.
        
        Args:
            config_path: Path to config.ini file
        """
        self.config_path = Path(config_path)
        self.config = configparser.ConfigParser()
        
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        self.config.read(self.config_path)
    
    def get(self, section: str, key: str, fallback: Any = None) -> Any:
        """
        Get configuration value.
        
        Args:
            section: Configuration section name
            key: Configuration key
            fallback: Default value if key not found
            
        Returns:
            Configuration value
        """
        return self.config.get(section, key, fallback=fallback)
    
    def getint(self, section: str, key: str, fallback: int = None) -> int:
        """Get integer configuration value."""
        return self.config.getint(section, key, fallback=fallback)
    
    def getfloat(self, section: str, key: str, fallback: float = None) -> float:
        """Get float configuration value."""
        return self.config.getfloat(section, key, fallback=fallback)
    
    def getboolean(self, section: str, key: str, fallback: bool = None) -> bool:
        """Get boolean configuration value."""
        return self.config.getboolean(section, key, fallback=fallback)
    
    @property
    def db_path(self) -> str:
        """Get database path."""
        return self.get('database', 'db_path', 'database/cycles_patterns.db')
    
    @property
    def market_data_path(self) -> str:
        """Get market data directory path."""
        return self.get('data_sources', 'market_data_path', '')
    
    @property
    def enable_yfinance(self) -> bool:
        """Check if yfinance is enabled."""
        return self.getboolean('data_sources', 'enable_yfinance', True)
    
    @property
    def cache_dir(self) -> str:
        """Get cache directory path."""
        return self.get('data_sources', 'cache_dir', 'data/cache')
    
    @property
    def default_bars(self) -> int:
        """Get default number of bars for analysis."""
        return self.getint('analysis', 'default_bars', 850)
    
    @property
    def min_cycle_length(self) -> int:
        """Get minimum cycle length."""
        return self.getint('analysis', 'min_cycle_length', 20)
    
    @property
    def max_cycle_length(self) -> int:
        """Get maximum cycle length."""
        return self.getint('analysis', 'max_cycle_length', 500)
    
    @property
    def bartels_threshold(self) -> float:
        """Get Bartels significance threshold."""
        return self.getfloat('analysis', 'bartels_threshold', 49.0)
    
    @property
    def enable_bartels_filter(self) -> bool:
        """Check if Bartels filtering is enabled."""
        return self.getboolean('analysis', 'enable_bartels_filter', True)

    @property
    def use_windowed_bartels(self) -> bool:
        """Check if windowed Bartels calculation is enabled (whitepaper methodology)."""
        return self.getboolean('analysis', 'use_windowed_bartels', True)

    @property
    def max_cycles(self) -> int:
        """Get maximum number of cycles to display."""
        return self.getint('analysis', 'max_cycles', 100)
    
    def get_all_settings(self) -> Dict[str, Dict[str, Any]]:
        """Get all configuration settings as nested dictionary."""
        return {section: dict(self.config.items(section)) 
                for section in self.config.sections()}


# Global configuration instance
_config_instance = None


def get_config(config_path: str = "config.ini") -> ConfigLoader:
    """
    Get global configuration instance (singleton pattern).
    
    Args:
        config_path: Path to config.ini file
        
    Returns:
        ConfigLoader instance
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = ConfigLoader(config_path)
    return _config_instance
