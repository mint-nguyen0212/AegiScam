-- Migration nền tảng (T-04): báo cáo, bằng chứng, thực thể, campaign, Blocklist, alert, chat, đóng góp.
-- Nguồn: docs/DATA_SCHEMA.md mục 5.1. Không tạo campaign_embeddings (thuộc B-09).
-- Vùng chung: cần Bro review trước khi merge (kiro.md §10).
--
-- Quy ước: khóa chính uuid mặc định gen_random_uuid(). Các giá trị enum dùng CHECK để DB chặn
-- giá trị lạ. Enum nằm trong backend/app/schemas/ai_enums.py.

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS vector;

-- reports: một lần gửi = một report (kiro.md §4 mục 2). Hết hạn sau 30 ngày (D7, retention).
CREATE TABLE reports (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    status           text NOT NULL CHECK (status IN ('processing', 'completed', 'failed')),
    consent_status   text,
    analysis_result  jsonb,
    error            jsonb,
    created_at       timestamptz NOT NULL DEFAULT now(),
    expires_at       timestamptz NOT NULL DEFAULT (now() + interval '30 days')
);

CREATE INDEX reports_expires_at_idx ON reports (expires_at);

-- evidences: mỗi ảnh hoặc đoạn text là một bằng chứng của report. position giữ thứ tự gửi lên.
-- text_content chỉ chứa bản đã che PII (DATA_SCHEMA.md mục 6).
CREATE TABLE evidences (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id     uuid NOT NULL REFERENCES reports (id) ON DELETE CASCADE,
    kind          text NOT NULL CHECK (kind IN ('text', 'image')),
    position      integer NOT NULL CHECK (position >= 0),
    storage_path  text,
    mime          text,
    text_content  text,
    quality       text,
    created_at    timestamptz NOT NULL DEFAULT now(),
    UNIQUE (report_id, position)
);

CREATE INDEX evidences_report_id_idx ON evidences (report_id);

-- extracted_entities: chỉ lưu thực thể role = suspect (kiro.md D2).
CREATE TABLE extracted_entities (
    id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id         uuid NOT NULL REFERENCES reports (id) ON DELETE CASCADE,
    entity_type       text NOT NULL CHECK (entity_type IN ('url', 'domain', 'phone', 'bank_account')),
    normalized_value  text NOT NULL,
    role              text NOT NULL CHECK (role = 'suspect'),
    created_at        timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX extracted_entities_report_id_idx ON extracted_entities (report_id);

-- campaigns: chỉ status = approved mới công khai (kiro.md §4 mục 6). is_sample theo D9.
CREATE TABLE campaigns (
    id                      text PRIMARY KEY,
    title                   text NOT NULL,
    scenario_family         text NOT NULL CHECK (scenario_family IN (
                                'fake_recruitment', 'bank_or_authority_impersonation',
                                'investment_scam', 'loan_scam', 'advance_fee',
                                'phishing_link', 'other_scam', 'none_detected')),
    summary                 text NOT NULL,
    status                  text NOT NULL CHECK (status IN ('draft', 'approved', 'retired')),
    requested_actions       jsonb NOT NULL DEFAULT '[]'::jsonb,
    psychological_tactics   jsonb NOT NULL DEFAULT '[]'::jsonb,
    indicators              jsonb NOT NULL DEFAULT '[]'::jsonb,
    timeline                jsonb NOT NULL DEFAULT '[]'::jsonb,
    audience_groups         jsonb NOT NULL DEFAULT '[]'::jsonb,
    first_seen              timestamptz,
    last_seen               timestamptz,
    report_count            integer NOT NULL DEFAULT 0 CHECK (report_count >= 0),
    distinct_reporters      integer NOT NULL DEFAULT 0 CHECK (distinct_reporters >= 0),
    is_sample               boolean NOT NULL DEFAULT false,
    created_at              timestamptz NOT NULL DEFAULT now()
);

-- campaign_reports: liên kết report với campaign đã khớp. Xóa report thì xóa liên kết.
CREATE TABLE campaign_reports (
    campaign_id  text NOT NULL REFERENCES campaigns (id) ON DELETE CASCADE,
    report_id    uuid NOT NULL REFERENCES reports (id) ON DELETE CASCADE,
    similarity   real,
    basis        jsonb NOT NULL DEFAULT '[]'::jsonb,
    PRIMARY KEY (campaign_id, report_id)
);

-- blocklist_entities: trạng thái no_report_found không được lưu (đó là kết quả khi không có dòng).
-- Unique (entity_type, normalized_value) đã tạo chỉ mục cho cặp cột này, nên không tạo thêm chỉ mục.
CREATE TABLE blocklist_entities (
    id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    entity_type         text NOT NULL CHECK (entity_type IN ('url', 'domain', 'phone', 'bank_account')),
    normalized_value    text NOT NULL,
    display_value       text NOT NULL,
    status              text NOT NULL CHECK (status IN ('reported', 'pending_verification')),
    report_count        integer NOT NULL DEFAULT 0 CHECK (report_count >= 0),
    first_reported_at   timestamptz,
    last_reported_at   timestamptz,
    campaign_id         text REFERENCES campaigns (id) ON DELETE SET NULL,
    is_sample           boolean NOT NULL DEFAULT false,
    UNIQUE (entity_type, normalized_value)
);

CREATE TABLE alerts (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_id  text NOT NULL REFERENCES campaigns (id) ON DELETE CASCADE,
    title        text NOT NULL,
    body         text NOT NULL,
    status       text NOT NULL,
    approved_at  timestamptz,
    is_sample    boolean NOT NULL DEFAULT false
);

-- chat: session có thể gắn với report hoặc campaign. Xóa report thì giữ lịch sử chat.
CREATE TABLE chat_sessions (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id    uuid REFERENCES reports (id) ON DELETE SET NULL,
    campaign_id  text REFERENCES campaigns (id) ON DELETE SET NULL,
    created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE chat_messages (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id  uuid NOT NULL REFERENCES chat_sessions (id) ON DELETE CASCADE,
    role        text NOT NULL CHECK (role IN ('user', 'assistant')),
    content     text NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX chat_messages_session_id_idx ON chat_messages (session_id);

-- contributions: bản ghi đã che PII. Khi report hết hạn và bị xóa, bản ghi này được giữ (SET NULL).
CREATE TABLE contributions (
    id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id         uuid UNIQUE REFERENCES reports (id) ON DELETE SET NULL,
    status            text NOT NULL CHECK (status IN ('declined', 'pending_review', 'approved', 'rejected')),
    region_code       text,
    audience_group    text,
    masked_summary    text,
    scenario_family   text,
    suspect_entities  jsonb NOT NULL DEFAULT '[]'::jsonb,
    created_at        timestamptz NOT NULL DEFAULT now()
);
