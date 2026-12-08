CREATE TABLE candles (
  time INTEGER PRIMARY KEY, open REAL NOT NULL, high REAL NOT NULL, low REAL NOT NULL, close REAL NOT NULL
);
CREATE TABLE sessions (
  slot INTEGER PRIMARY KEY,
  status TEXT NOT NULL CHECK (status IN ('PROCESSING', 'RECORDED')),
  decision TEXT NOT NULL DEFAULT 'NO_TRADE' CHECK (decision IN ('LONG', 'SHORT', 'NO_TRADE')),
  reason TEXT,
  evidence TEXT,
  reports TEXT,
  reference_time INTEGER, reference_price REAL, risk_distance REAL, candidate_units REAL
);
CREATE TABLE observations (
  slot INTEGER PRIMARY KEY REFERENCES sessions(slot),
  observed_at INTEGER NOT NULL,
  observed_close REAL NOT NULL,
  directional_r REAL NOT NULL
);
CREATE UNIQUE INDEX one_direction_per_bar ON sessions(reference_time) WHERE decision IN ('LONG', 'SHORT');
