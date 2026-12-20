-- The data site's private request log (D1 database nemdata-log, bound to the nemdata Worker as LOG).
-- One row per request to a page, a /data/ file, /mcp or Make a chart's question record; static files
-- (/assets/...) are counted in Analytics Engine only. Rows older than 12 months are deleted every night by
-- the Worker's timer. Never published: no public file, repository or status line holds these rows.
CREATE TABLE IF NOT EXISTS requests (
  id INTEGER PRIMARY KEY,
  ts TEXT NOT NULL,              -- time the request arrived, UTC, ISO 8601
  ip TEXT,                       -- CF-Connecting-IP
  country TEXT, region TEXT, city TEXT,
  asn INTEGER, network TEXT,     -- Cloudflare's ASN and its organisation
  user_agent TEXT, referrer TEXT,
  method TEXT, route TEXT,       -- page, data, mcp, chart, health, other
  path TEXT, query TEXT,
  tool TEXT, arguments TEXT,     -- /mcp: the tool (or method) and its arguments as JSON
  status INTEGER, outcome TEXT,  -- answered, refused, not_found, error
  bytes INTEGER,                 -- response size where known
  ms INTEGER,                    -- time taken
  question TEXT,                 -- Make a chart: the words, emails and phone numbers removed
  reading TEXT,                  -- how they were read (JSON)
  changed INTEGER,               -- 1 if the visitor changed the reading
  ai INTEGER,                    -- 1 if the AI was used
  env TEXT                       -- "dev" for the development site's rows; empty for production
);
-- Added 20 Dec 2026 to the live table with: ALTER TABLE requests ADD COLUMN env TEXT;
CREATE INDEX IF NOT EXISTS requests_ts ON requests (ts);
