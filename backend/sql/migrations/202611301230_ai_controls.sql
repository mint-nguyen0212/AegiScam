-- Bộ đếm lượt gọi Bedrock theo ngày và cờ tắt khẩn cấp (T-04 mục 9, kiro.md §12, AI_DESIGN.md K1).
-- Vùng chung: cần Bro review trước khi merge (kiro.md §10).
--
-- ai_usage_daily: một dòng cho mỗi ngày (GMT+7). Cột calls là số lượt đã gọi trong ngày.
-- ai_controls: cờ key/value. Dòng 'bedrock_enabled' = false sẽ chặn mọi lượt gọi Bedrock ngay.

CREATE TABLE ai_usage_daily (
    day         date PRIMARY KEY,
    calls       integer NOT NULL DEFAULT 0 CHECK (calls >= 0),
    updated_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE ai_controls (
    key      text PRIMARY KEY,
    enabled  boolean NOT NULL
);

INSERT INTO ai_controls (key, enabled) VALUES ('bedrock_enabled', true)
ON CONFLICT (key) DO NOTHING;
