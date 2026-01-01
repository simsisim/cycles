"""
Cycle Analysis Dashboard
Main entry point for the application.
"""

import sys
from pathlib import Path
import streamlit.web.cli as stcli

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from database.db_manager import DatabaseManager
from src.utils.config_loader import get_config


def initialize_app():
    """Initialize the application (database, config, etc.)."""
    try:
        # Load configuration
        config = get_config("config.ini")
        print("✓ Configuration loaded")
        
        # Initialize database
        db = DatabaseManager(config.db_path)
        print(f"✓ Database initialized at {config.db_path}")
        
        return True
    except Exception as e:
        print(f"✗ Initialization error: {e}")
        return False


def main():
    """Main entry point."""
    print("=" * 60)
    print("Cycle Analysis Dashboard")
    print("=" * 60)
    
    # Initialize
    if not initialize_app():
        sys.exit(1)
    
    # Launch Streamlit dashboard
    dashboard_path = project_root / "src" / "ui" / "dashboard.py"
    
    sys.argv = [
        "streamlit",
        "run",
        str(dashboard_path),
        "--server.port=8501",
        "--server.headless=true",
        "--browser.gatherUsageStats=false"
    ]
    
    sys.exit(stcli.main())


if __name__ == "__main__":
    main()
