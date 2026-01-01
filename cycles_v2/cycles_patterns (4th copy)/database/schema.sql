-- Cycle Analysis Dashboard Database Schema

-- Symbols table: stores basic information about financial instruments
CREATE TABLE IF NOT EXISTS symbols (
    symbol_id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL UNIQUE,
    name TEXT,
    source TEXT NOT NULL,  -- "yahoo", "csv", "market_data"
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_updated TIMESTAMP
);

-- Price data table: stores historical price data
CREATE TABLE IF NOT EXISTS price_data (
    data_id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol_id INTEGER NOT NULL,
    timestamp INTEGER NOT NULL,
    open REAL,
    high REAL,
    low REAL,
    close REAL NOT NULL,
    volume INTEGER,
    FOREIGN KEY (symbol_id) REFERENCES symbols(symbol_id) ON DELETE CASCADE,
    UNIQUE(symbol_id, timestamp)
);

CREATE INDEX IF NOT EXISTS idx_price_symbol_time ON price_data(symbol_id, timestamp);

-- Detected cycles table: stores cycle analysis results
CREATE TABLE IF NOT EXISTS detected_cycles (
    cycle_id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol_id INTEGER NOT NULL,
    length INTEGER NOT NULL,
    amplitude REAL NOT NULL,
    strength REAL NOT NULL,
    bartels_significance REAL NOT NULL,
    phase REAL,
    status TEXT,
    power REAL,
    detection_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    analysis_params TEXT,  -- JSON: {bars: 850, method: "fft"}
    FOREIGN KEY (symbol_id) REFERENCES symbols(symbol_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_cycles_symbol ON detected_cycles(symbol_id);

-- Watchlists table: stores user-created watchlists
CREATE TABLE IF NOT EXISTS watchlists (
    watchlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Watchlist items: many-to-many relationship
CREATE TABLE IF NOT EXISTS watchlist_items (
    watchlist_id INTEGER NOT NULL,
    symbol_id INTEGER NOT NULL,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (watchlist_id, symbol_id),
    FOREIGN KEY (watchlist_id) REFERENCES watchlists(watchlist_id) ON DELETE CASCADE,
    FOREIGN KEY (symbol_id) REFERENCES symbols(symbol_id) ON DELETE CASCADE
);

-- Saved studies table: stores published ideas
CREATE TABLE IF NOT EXISTS saved_studies (
    study_id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    notes TEXT,
    is_public BOOLEAN DEFAULT 0,
    expiration_date TIMESTAMP,
    selected_cycles TEXT,  -- JSON array of cycle_ids
    chart_snapshot BLOB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (symbol_id) REFERENCES symbols(symbol_id) ON DELETE CASCADE
);

-- User settings table: stores configuration preferences
CREATE TABLE IF NOT EXISTS user_settings (
    setting_key TEXT PRIMARY KEY,
    setting_value TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
