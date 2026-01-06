CREATE TABLE IF NOT EXISTS repos (
  id        BIGINT PRIMARY KEY,
  name      TEXT     NOT NULL,
  language  TEXT,
  commits   INTEGER,
  has_tests BOOLEAN,
  has_ci    BOOLEAN    
);
