"""
Database manager for cycle analysis dashboard.
Handles database connections, initialization, and CRUD operations.
"""

import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import json


class DatabaseManager:
    """Manages SQLite database operations."""
    
    _instance = None
    
    def __new__(cls, db_path: str = "database/cycles_patterns.db"):
        """Singleton pattern to ensure only one database connection."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, db_path: str = "database/cycles_patterns.db"):
        """
        Initialize database manager.
        
        Args:
            db_path: Path to SQLite database file
        """
        if self._initialized:
            return
            
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database schema
        self._init_database()
        self._initialized = True
    
    def _init_database(self):
        """Initialize database schema from schema.sql."""
        schema_path = Path(__file__).parent / "schema.sql"
        
        if not schema_path.exists():
            raise FileNotFoundError(f"Schema file not found: {schema_path}")
        
        with open(schema_path, 'r') as f:
            schema_sql = f.read()
        
        conn = self.get_connection()
        try:
            conn.executescript(schema_sql)
            conn.commit()
        finally:
            conn.close()
    
    def get_connection(self) -> sqlite3.Connection:
        """
        Get database connection.
        
        Returns:
            SQLite connection object
        """
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        return conn
    
    # ===== Symbol Operations =====
    
    def add_symbol(self, symbol: str, name: str = None, source: str = "yahoo") -> int:
        """
        Add a new symbol to the database.
        
        Args:
            symbol: Symbol ticker (e.g., "AAPL:yfi")
            name: Display name
            source: Data source ("yahoo", "csv", "market_data")
            
        Returns:
            symbol_id of the inserted symbol
        """
        conn = self.get_connection()
        try:
            cursor = conn.execute(
                """INSERT OR IGNORE INTO symbols (symbol, name, source, last_updated)
                   VALUES (?, ?, ?, ?)""",
                (symbol, name, source, datetime.now())
            )
            conn.commit()
            
            # Get the symbol_id
            cursor = conn.execute("SELECT symbol_id FROM symbols WHERE symbol = ?", (symbol,))
            row = cursor.fetchone()
            return row[0] if row else None
        finally:
            conn.close()
    
    def get_symbol(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get symbol information by ticker."""
        conn = self.get_connection()
        try:
            cursor = conn.execute("SELECT * FROM symbols WHERE symbol = ?", (symbol,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()
    
    def get_all_symbols(self) -> List[Dict[str, Any]]:
        """Get all symbols from the database."""
        conn = self.get_connection()
        try:
            cursor = conn.execute("SELECT * FROM symbols ORDER BY symbol")
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
    
    # ===== Price Data Operations =====
    
    def add_price_data(self, symbol_id: int, data: List[Tuple]) -> int:
        """
        Add price data for a symbol.
        
        Args:
            symbol_id: Symbol ID
            data: List of tuples (timestamp, open, high, low, close, volume)
            
        Returns:
            Number of rows inserted
        """
        conn = self.get_connection()
        try:
            cursor = conn.executemany(
                """INSERT OR REPLACE INTO price_data 
                   (symbol_id, timestamp, open, high, low, close, volume)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [(symbol_id, *row) for row in data]
            )
            conn.commit()
            return cursor.rowcount
        finally:
            conn.close()
    
    def get_price_data(self, symbol_id: int, limit: int = None) -> List[Dict[str, Any]]:
        """
        Get price data for a symbol.
        
        Args:
            symbol_id: Symbol ID
            limit: Optional limit on number of rows (most recent)
            
        Returns:
            List of price data dictionaries
        """
        conn = self.get_connection()
        try:
            query = "SELECT * FROM price_data WHERE symbol_id = ? ORDER BY timestamp DESC"
            if limit:
                query += f" LIMIT {limit}"
            
            cursor = conn.execute(query, (symbol_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
    
    # ===== Cycle Operations =====
    
    def save_cycles(self, symbol_id: int, cycles: List[Dict[str, Any]], 
                    analysis_params: Dict[str, Any] = None) -> int:
        """
        Save detected cycles for a symbol.
        
        Args:
            symbol_id: Symbol ID
            cycles: List of cycle dictionaries with keys: length, amplitude, strength, etc.
            analysis_params: Analysis parameters as dictionary
            
        Returns:
            Number of cycles saved
        """
        # Clear existing cycles for this symbol
        conn = self.get_connection()
        try:
            conn.execute("DELETE FROM detected_cycles WHERE symbol_id = ?", (symbol_id,))
            
            params_json = json.dumps(analysis_params) if analysis_params else None
            
            for cycle in cycles:
                conn.execute(
                    """INSERT INTO detected_cycles 
                       (symbol_id, length, amplitude, strength, bartels_significance, 
                        phase, status, power, analysis_params)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (symbol_id, cycle.get('length'), cycle.get('amplitude'),
                     cycle.get('strength'), cycle.get('bartels', 0),
                     cycle.get('phase'), cycle.get('status'), cycle.get('power'),
                     params_json)
                )
            
            conn.commit()
            return len(cycles)
        finally:
            conn.close()
    
    def get_cycles(self, symbol_id: int) -> List[Dict[str, Any]]:
        """Get all detected cycles for a symbol."""
        conn = self.get_connection()
        try:
            cursor = conn.execute(
                """SELECT * FROM detected_cycles 
                   WHERE symbol_id = ? 
                   ORDER BY bartels_significance DESC""",
                (symbol_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
    
    # ===== Watchlist Operations =====
    
    def create_watchlist(self, name: str, description: str = None) -> int:
        """Create a new watchlist."""
        conn = self.get_connection()
        try:
            cursor = conn.execute(
                "INSERT INTO watchlists (name, description) VALUES (?, ?)",
                (name, description)
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()
    
    def add_to_watchlist(self, watchlist_id: int, symbol_id: int):
        """Add a symbol to a watchlist."""
        conn = self.get_connection()
        try:
            conn.execute(
                "INSERT OR IGNORE INTO watchlist_items (watchlist_id, symbol_id) VALUES (?, ?)",
                (watchlist_id, symbol_id)
            )
            conn.commit()
        finally:
            conn.close()
    
    def get_watchlist_symbols(self, watchlist_id: int) -> List[Dict[str, Any]]:
        """Get all symbols in a watchlist."""
        conn = self.get_connection()
        try:
            cursor = conn.execute(
                """SELECT s.* FROM symbols s
                   JOIN watchlist_items wi ON s.symbol_id = wi.symbol_id
                   WHERE wi.watchlist_id = ?
                   ORDER BY s.symbol""",
                (watchlist_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
    
    # ===== Settings Operations =====
    
    def set_setting(self, key: str, value: str):
        """Set a user setting."""
        conn = self.get_connection()
        try:
            conn.execute(
                """INSERT OR REPLACE INTO user_settings (setting_key, setting_value, updated_at)
                   VALUES (?, ?, ?)""",
                (key, value, datetime.now())
            )
            conn.commit()
        finally:
            conn.close()
    
    def get_setting(self, key: str, default: str = None) -> Optional[str]:
        """Get a user setting."""
        conn = self.get_connection()
        try:
            cursor = conn.execute(
                "SELECT setting_value FROM user_settings WHERE setting_key = ?",
                (key,)
            )
            row = cursor.fetchone()
            return row[0] if row else default
        finally:
            conn.close()
