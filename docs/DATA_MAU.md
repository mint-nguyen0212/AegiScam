# AegiScam — B-05 Data Factory: Data Specification

**Version:** 2.0  
**Status:** Working Specification  
**Owner:** Data Owner — B-05  
**Purpose:** Define the sample datasets, evaluation data, data attributes, and validation requirements for AegiScam.

---

# 1. Overview

## 1.1. Objective

B-05 is responsible for preparing synthetic sample data and evaluation datasets for AegiScam's AI pipeline.

The datasets are used to:
- Represent known scam scenarios and campaigns.
- Provide sample entities for Blocklist lookup.
- Evaluate AI analysis and campaign matching.
- Evaluate behavior across different evidence and consent conditions.
- Provide synthetic chat screenshots for multimodal analysis testing.
- Support deterministic data validation and reproducibility.

All sample data must be synthetic. No real victim information, real personal identifiers, or actual scammer contact information may be included.

## 1.2. Scope

B-05 includes:

| Dataset / Component | File or directory |
|---|---|
| Scam scenario taxonomy | `data/sample/campaigns/taxonomy.json` |
| Campaign fixtures | `data/sample/campaigns/campaigns.sample.json` |
| Blocklist entity fixtures | `data/sample/campaigns/blocklist_entities.sample.json` |
| Chat image renderer | `data/sample/eval/gen/render_chat_image.py` |
| Dataset validator | `data/sample/eval/gen/validate_dataset.py` |
| Development evaluation data | `data/sample/eval/dev/*.jsonl` |
| Test evaluation data | `data/sample/eval/test/*.jsonl` |
| Synthetic images | `data/sample/images/` |
| Documentation | `data/sample/README.md` |
| Tests | `backend/tests/ai/test_data_factory.py` |

B-05 does not own:
- `data/sample/knowledge/`
- `data/sample/outbreaks/`
- `data/sample/blocklist/min_seed.json`
- `data/sample/geo/`

Knowledge and Outbreak sample datasets belong to B-12. The minimal Blocklist seed and geographic data are maintained by the teammate responsible for those components.

B-05 may ensure compatibility with these datasets but must not redefine their ownership.

---

# 2. Source of Truth and Schema Alignment

The following references must be used when implementing B-05:

1. `.kiro/steering/kiro.md`: project-level architecture, business rules, privacy constraints, and D1–D11 decisions.
2. `ai_enums.py`: authoritative enum definitions.
3. `DATA_SCHEMA.md`: consolidated data schema and implementation status.
4. `docs/DATA_MAU.md`: B-05 sample data specification.

Important distinctions:

- A written specification does not automatically mean that the corresponding implementation already exists.
- Sample fixture schemas are not necessarily identical to database schemas.
- AI request/response schemas, database schemas, and sample fixture schemas must remain distinguishable.
- When sample fields differ from database fields, the mapping must be explicitly documented.

Do not invent enum values or change established business decisions without approval.

---

# 3. Shared Enums

The following values must match `ai_enums.py` exactly.

## 3.1. AnalysisStatus

- `known_campaign`
- `known_campaign_variant`
- `novel_candidate`
- `insufficient_evidence`

## 3.2. ReportStatus

- `processing`
- `completed`
- `failed`

## 3.3. BlocklistStatus

- `reported`
- `pending_verification`
- `no_report_found`

Important:
- `no_report_found` is a lookup result, not a stored Blocklist entity status.
- A missing Blocklist record does not mean that an entity is safe.

## 3.4. EntityType

- `url`
- `domain`
- `phone`
- `bank_account`

## 3.5. RiskLevel

- `low`
- `medium`
- `high`

## 3.6. EvidenceKind

- `text`
- `image`

## 3.7. ScenarioFamily

Exactly 8 values:

1. `fake_recruitment`
2. `bank_or_authority_impersonation`
3. `investment_scam`
4. `loan_scam`
5. `advance_fee`
6. `phishing_link`
7. `other_scam`
8. `none_detected`

## 3.8. CampaignStatus

- `draft`
- `approved`
- `retired`

## 3.9. AudienceGroup

- `student`
- `office_worker`
- `elderly`
- `jobseeker`
- `small_business`
- `other`

---

# 4. Dataset 1 — Scenario Taxonomy

**File:** `data/sample/campaigns/taxonomy.json`

## 4.1. Purpose

Defines the supported scam scenario families used by AI analysis, campaign classification, and evaluation.

## 4.2. Structure

The root must be a JSON object containing `scenario_families`.

Each item must contain:

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Exact ScenarioFamily enum value |
| `label_vi` | string | Vietnamese display name |
| `description` | string | Description of the scenario family |
| `typical_indicators` | array[string] | Common signs or indicators |
| `typical_tactics` | array[string] | Common psychological or operational tactics |

Example structure:

    {
      "scenario_families": [
        {
          "id": "fake_recruitment",
          "label_vi": "Tuyển cộng tác viên giả",
          "description": "...",
          "typical_indicators": [],
          "typical_tactics": []
        }
      ]
    }

The example illustrates the structure only. All 8 enum values must be included in the actual file.

## 4.3. Special rule: none_detected

`none_detected` must not be interpreted as proof that the content is safe.

Recommended description:

"Chưa phát hiện đủ dấu hiệu để xác định nội dung thuộc một kịch bản lừa đảo cụ thể."

Its typical indicators and tactics may be empty arrays.

The D1 rule must be respected:

- `scenario_family = none_detected`
- `analysis_status = insufficient_evidence`
- `risk_level = low`

---

# 5. Dataset 2 — Campaign Fixtures

**File:** `data/sample/campaigns/campaigns.sample.json`

## 5.1. Purpose

Contains synthetic campaign examples representing known scam campaigns.

These fixtures support:
- Campaign retrieval.
- Campaign matching.
- AI analysis.
- Variant recognition.
- Evaluation ground truth.

## 5.2. Dataset requirements

- Exactly 8 campaigns.
- Root JSON structure must be an array.
- All campaigns must have `status = approved`.
- All campaigns must have `is_sample = true`.
- Campaign IDs must be lowercase slugs without Vietnamese accents.
- Every `scenario_family` must match ScenarioFamily.
- Every `audience_groups` value must match AudienceGroup.

Do not use an object envelope such as `{version, description, campaigns}` as the root structure.

## 5.3. Campaign attributes

| Attribute | Type | Required | Description |
|---|---|---|---|
| `id` | string | Yes | Stable campaign identifier |
| `title` | string | Yes | Campaign display title |
| `scenario_family` | string | Yes | ScenarioFamily enum |
| `summary` | string | Yes | Campaign summary |
| `requested_actions` | array[string] | Yes | Actions requested from victims |
| `psychological_tactics` | array[string] | Yes | Psychological manipulation tactics |
| `indicators` | array[string] | Yes | Typical indicators |
| `audience_groups` | array[string] | Yes | Target audience enum values |
| `timeline` | array[object] | Yes | Three campaign events |
| `status` | string | Yes | CampaignStatus enum |
| `is_sample` | boolean | Yes | Must be true |

Each timeline must contain exactly 3 objects:

    {
      "date": "YYYY-MM-DD",
      "event": "Description of the event"
    }

Do not add computed aggregation fields such as:
- `first_seen`
- `last_seen`
- `report_count`
- `distinct_reporters`

These belong to other data or aggregation layers, not the original campaign fixture.

## 5.4. The 8 established campaigns

These campaign IDs and family assignments must remain stable.

| # | Campaign ID | ScenarioFamily | Main mechanism |
|---|---|---|---|
| 1 | `cv-don-hang-nhanh` | `fake_recruitment` | Fake collaborator/task-order recruitment requiring deposits to unlock tasks or commissions |
| 2 | `bank-xac-minh-tai-khoan` | `bank_or_authority_impersonation` | Bank impersonation requesting account verification or sensitive information |
| 3 | `dau-tu-sinh-loi-24h` | `investment_scam` | Promises of fast or unusually high investment returns |
| 4 | `vay-nhanh-khong-the-chap` | `loan_scam` | Fake quick loans requiring upfront dossier, insurance, or disbursement fees |
| 5 | `nhan-qua-trung-thuong` | `advance_fee` | Fake prize or gift requiring payment before receipt |
| 6 | `xac-minh-tai-khoan-online` | `phishing_link` | Fake websites or links used to collect credentials, OTPs, or payment information |
| 7 | `ho-tro-hoan-tien-gia` | `other_scam` | Fake customer support or refund assistance manipulating victims directly through chat |
| 8 | `bank-canh-bao-giao-dich` | `bank_or_authority_impersonation` | Fake bank or authority warning about suspicious transactions and threatening consequences |

## 5.5. Important distinction: fake refund mechanisms

Two refund-related scenarios must remain distinct.

### A. Link-based fake refund

Campaign:
`xac-minh-tai-khoan-online`

Scenario family:
`phishing_link`

Mechanism:
- Victim receives a fake refund or account-verification link.
- The link directs the victim to a fraudulent website or portal.
- The website attempts to collect login credentials, OTP, or payment information.

### B. Direct chat-based fake refund support

Campaign:
`ho-tro-hoan-tien-gia`

Scenario family:
`other_scam`

Mechanism:
- Scammer impersonates customer support, a bank, or a shipping service.
- The victim is manipulated through direct conversation.
- Scammer may request OTP, screen sharing, money transfers, or transaction confirmation.
- The primary mechanism is conversational manipulation rather than a fake website.

Do not merge these two mechanisms into a single campaign.

## 5.6. Campaign variant requirement

Evaluation examples categorized as `campaign_variant` must demonstrate meaningful variations.

A variant should differ in one or more substantial aspects:
- Requested actions.
- Psychological tactics.
- Communication channels.
- Operational sequence.
- Indicators.
- Target audience.
- Campaign presentation.

Changing only the sender name, amount of money, or wording is not sufficient.

The two bank campaigns provide the required same-family campaign pair.

---

# 6. Dataset 3 — Blocklist Sample Entities

**File:** `data/sample/campaigns/blocklist_entities.sample.json`

## 6.1. Purpose

Contains synthetic suspicious entities for testing Blocklist lookup and status handling.

This is a fuller B-05 sample fixture. It is separate from the teammate-owned minimal seed file:

`data/sample/blocklist/min_seed.json`

## 6.2. Minimum dataset size

At least 28 entities:

| Entity category | Minimum |
|---|---:|
| Domains | 12 |
| Phone identifiers | 8 |
| Bank account identifiers | 8 |
| Total | 28 |

## 6.3. Attributes

The root structure must be a JSON array.

Each entity must contain:

| Attribute | Type | Description |
|---|---|---|
| `type` | string | EntityType enum |
| `value` | string | Synthetic entity value |
| `status` | string | `reported` or `pending_verification` |
| `campaign_id` | string/null | Related campaign ID |
| `report_count` | integer | Number of reports |
| `first_reported_at` | string | ISO-8601 UTC timestamp |
| `last_reported_at` | string | ISO-8601 UTC timestamp |
| `is_sample` | boolean | Must be true |

## 6.4. Synthetic identifier conventions

Use synthetic identifiers only.

### Domains

Use `.example` domains.

Examples:
- `bank-verify.example`
- `quick-job.example`

### Phone identifiers

Use the synthetic convention:

`0900000xxx`

### Bank account identifiers

Use 12-digit identifiers beginning with:

`9999`

These conventions identify synthetic test values. They do not guarantee that every generated number or account is impossible in real-world systems.

## 6.5. Status distribution

Target approximately:
- 70% `reported`
- 30% `pending_verification`

The dataset must include entities that do not appear in the fixture. These are required for `blocklist_missing` evaluation.

Important:
- `no_report_found` is a lookup outcome, not an entity status.
- Do not create stored entities with status `no_report_found`.

## 6.6. Sample fixture vs database schema

Do not confuse sample fixture attributes with database fields.

Sample fixture:

- `type`
- `value`

Database layer may use:

- `entity_type`
- `normalized_value`
- `display_value`

The seed or mapping layer must explicitly transform the fixture representation into the database representation.

Mapping rules (đã chốt):
- `type` → `entity_type`.
- `value` → `normalized_value`.
- `display_value` is generated by the seed loader (T-06) from `value`. The fixture does not carry this field.

The API Blocklist lookup supports:
- `url`
- `phone`
- `bank_account`

Although `domain` is an EntityType, it is not necessarily a standalone API lookup type. A URL lookup may accept a URL or domain value.

---

# 7. Dataset 4 — Evaluation Dataset

**Directories:**
- `data/sample/eval/dev/`
- `data/sample/eval/test/`

Format: JSONL

## 7.1. Purpose

Evaluate AegiScam's AI analysis behavior across known campaigns, unknown scenarios, insufficient evidence, legitimate content, Blocklist results, and consent conditions.

The dataset must have manually defined ground-truth labels.

## 7.2. Dataset size and split

Exactly 100 samples.

- 70 samples in dev.
- 30 samples in test.

10 evaluation groups, each containing 10 samples:

- 7 dev.
- 3 test.

## 7.3. Evaluation groups

| Group | Purpose |
|---|---|
| `known_campaign` | Content matching an existing approved campaign |
| `campaign_variant` | Meaningful variant of an existing campaign |
| `novel_candidate` | Suspicious scenario not sufficiently represented by existing campaigns |
| `insufficient_evidence` | Insufficient information to determine a specific scam scenario |
| `legitimate_content` | Ordinary legitimate content without sufficient scam indicators |
| `blocklist_reported` | Entity with Blocklist status `reported` |
| `blocklist_pending` | Entity with Blocklist status `pending_verification` |
| `blocklist_missing` | Entity absent from the Blocklist fixture |
| `multi_evidence` | Analysis combining multiple evidence images |
| `consent_declined` | User declines optional contribution consent |

## 7.4. Sample attributes

Each JSONL record must contain:

| Attribute | Type | Required | Description |
|---|---|---|---|
| `sample_id` | string | Yes | Unique sample ID |
| `group` | string | Yes | Evaluation group |
| `split` | string | Yes | `dev` or `test` |
| `text` | string/null | Yes | Text evidence |
| `image_files` | array[string] | Yes | Associated image paths |
| `expected_status` | string | Yes | AnalysisStatus enum |
| `expected_scenario_family` | string | Yes | ScenarioFamily enum |
| `expected_risk_level` | string | Yes | RiskLevel enum |
| `expected_campaign_id` | string/null | Yes | Expected matched campaign |
| `expected_target_audience` | string/null | Yes | AudienceGroup enum or null |
| `expected_entities` | array | Yes | Expected extracted suspicious entities |
| `expected_blocklist` | array | Yes | Expected Blocklist results |
| `consent` | boolean/null | Yes | Contribution consent |
| `is_synthetic` | boolean | Yes | Must be true |
| `reviewed` | boolean | Yes | True only after manual review |

`expected_target_audience` must always be present, but may be null.

The exact nested structure of `expected_entities` and `expected_blocklist` must be aligned with the current AI schema and protocol in `DATA_SCHEMA.md`. Do not invent incompatible nested fields.

Đã chốt cho hai trường này:
- `expected_entities`: list of `{"type": "...", "value": "...", "role": "suspect"}`, giá trị đã chuẩn hóa.
- `expected_blocklist`: list of `{"type": "...", "value": "...", "blocklist_status": "..."}`. Tên field là `blocklist_status` (khớp `ResolvedEntity`).
- Mẫu có domain trong `expected_blocklist` dùng `"type": "url"` (loại tra cứu API). Không dùng `"type": "domain"`.

## 7.5. Ground-truth rules

### known_campaign

- `expected_status = known_campaign`
- Expected campaign must exist and be approved.
- Expected scenario family must match the campaign.

### campaign_variant

- `expected_status = known_campaign_variant`
- Expected campaign must exist and be approved.
- The sample must exhibit a meaningful behavioral or tactical variant.

### novel_candidate

- `expected_status = novel_candidate`
- Must represent a suspicious scenario not sufficiently represented by existing campaigns.
- Do not assign an existing campaign merely because some generic indicators overlap.

### insufficient_evidence

- `expected_status = insufficient_evidence`
- Use when the available evidence is insufficient to establish a specific scam scenario.

### legitimate_content

- `expected_status = insufficient_evidence`
- `expected_scenario_family = none_detected`
- `expected_risk_level = low`

Legitimate content must not be treated as a guarantee of safety in real-world analysis.

### blocklist_reported

- Refer to an entity present in the fixture.
- Its fixture status must be `reported`.
- Expected lookup result must match the current Blocklist contract.

### blocklist_pending

- Refer to an entity present in the fixture.
- Its fixture status must be `pending_verification`.
- Expected lookup result must match the current Blocklist contract.

### blocklist_missing

- Refer to an entity absent from the fixture.
- Expected lookup result must be `no_report_found`.
- Do not interpret `no_report_found` as safe.

### multi_evidence

- Each sample must reference 2–3 images.
- All images belong to one analysis case.
- The expected result represents the combined evidence, not independent analyses for each image.

### consent_declined

- `consent = false`.
- Personal analysis must still be returned.
- Declining contribution consent must not prevent analysis.
- Do not store or contribute the sample as a community report when consent is declined.

## 7.6. Dev/test separation

- No duplicate sample IDs.
- No duplicate content between dev and test.
- Do not use test samples to tune prompts, thresholds, retrieval parameters, or model behavior.
- Test split is reserved for final evaluation and B-13.
- Fix random seeds for reproducible generation.
- `reviewed = true` only after manual human review.

---

# 8. Dataset 5 — Synthetic Chat Images

**Directory:** `data/sample/images/`

## 8.1. Purpose

Provides synthetic screenshots for multimodal AI analysis.

The screenshots simulate chat interfaces such as:
- SMS.
- Zalo-like conversations.
- Messenger-like conversations.

All text and identifiers must be synthetic.

## 8.2. File naming

Use:

`<sample_id>_<n>.png`

Examples:
- `known-001_1.png`
- `multi-001_1.png`
- `multi-001_2.png`

`sample_id` uses hyphens (for example `known-001`). Image file names keep the hyphen.

## 8.3. Rendering requirements

- Use Noto Sans with Vietnamese glyph support.
- Include a small watermark: `Dữ liệu mẫu`.
- Preserve readable text.
- Simulate realistic message layouts without copying real users' conversations.
- Optional blur, crop, or low-resolution transformations may be used for insufficient-evidence samples.
- Ensure that all paths referenced by JSONL files exist.

Font licensing information must be documented. Include the appropriate OFL license in the font asset directory.

---

# 9. Data Generation and Validation Utilities

## 9.1. generate_samples.py (đã bỏ)

Không có script sinh mẫu. Dữ liệu eval (`data/sample/eval/{dev,test}/*.jsonl`) do Data Owner tự viết. LLM không được dùng để sinh nhãn ground truth (xem mục 7.5).

Generation utilities may automate formatting, rendering inputs, or deterministic transformations. They must not invent business-level ground truth.

## 9.2. render_chat_image.py

**Path:** `data/sample/eval/gen/render_chat_image.py`

Responsibilities:
- Render synthetic chat screenshots.
- Support Vietnamese text.
- Follow image naming conventions.
- Add the required watermark.
- Generate images referenced by evaluation samples.

## 9.3. validate_dataset.py

**Path:** `data/sample/eval/gen/validate_dataset.py`

Must validate:

### Taxonomy
- Exactly 8 ScenarioFamily entries.
- No duplicate IDs.
- Every ID matches `ai_enums.py`.
- Required attributes exist.

### Campaigns
- Exactly 8 campaign records.
- Root is a JSON array.
- Required fields and types are valid.
- Campaign IDs are unique.
- All scenario families and audience groups are valid.
- All statuses are valid.
- Every campaign is approved and marked as sample.
- Every timeline contains exactly 3 events.
- No unsupported aggregation fields are introduced.

### Blocklist
- At least 28 entities.
- At least 12 domains.
- At least 8 phone identifiers.
- At least 8 bank account identifiers.
- All identifiers follow synthetic conventions.
- All statuses are valid.
- Referenced campaign IDs exist or are null.
- `first_reported_at` and `last_reported_at` are valid ISO-8601 UTC timestamps.
- `first_reported_at` must not be later than `last_reported_at`.

### Evaluation
- Exactly 100 samples.
- Exactly 10 groups.
- Exactly 10 samples per group.
- Exactly 7 dev and 3 test samples per group.
- Unique sample IDs.
- Valid enums.
- Required fields exist.
- Expected campaign references exist and are approved.
- Image paths exist.
- No duplicate content across dev/test.
- `blocklist_reported` and `blocklist_pending` reference entities with matching fixture statuses.
- `blocklist_missing` references entities absent from the fixture.
- `consent_declined` has `consent=false`.
- `is_synthetic=true`.
- `reviewed` is a boolean.

### Images
- Every referenced image exists.
- File naming follows the required convention.
- Vietnamese text is rendered correctly.
- Image dimensions are valid.

The validator must report clear errors with file paths, sample IDs, and field names.

Do not weaken validation rules merely to make invalid data pass.

---

# 10. Privacy and Data Safety

All B-05 data must be synthetic.

Follow the project privacy requirements:

1. Only suspicious entities should flow into extracted entity storage or the Blocklist workflow.
2. Victim personal information must be masked and must not be stored in raw form.
3. `role=other` entities or victim PII must not be treated as suspicious entities automatically.
4. `no_report_found` must never be interpreted as a safety guarantee.
5. Community aggregate statistics must respect the minimum threshold of 5 unique reporters (k >= 5).
6. When k < 5, public aggregate counts must be hidden or null.
7. Timestamps must use ISO-8601 UTC.
8. Consent refusal must not prevent personal analysis, but must prevent community contribution.

---

# 11. Sample Data Documentation

**File:** `data/sample/README.md`

Must document:

- Purpose of each dataset.
- Dataset structure and field descriptions.
- Synthetic-data policy.
- How campaign fixtures relate to taxonomy.
- How Blocklist fixture entities relate to campaigns.
- How evaluation samples relate to campaigns and Blocklist entities.
- How image files relate to evaluation samples.
- How to generate images.
- How to run validation.
- How to reproduce generated outputs.
- Font source and license.

---

# 12. Tests

**Suggested test file:** `backend/tests/ai/test_data_factory.py`

Tests should cover:
- Taxonomy schema and enum validation.
- Campaign schema and reference validation.
- Blocklist fixture counts and statuses.
- Evaluation dataset counts and split distribution.
- Duplicate sample detection.
- Campaign and Blocklist consistency.
- Missing image detection.
- Synthetic identifier conventions.
- Consent rules.
- Image dimensions and Vietnamese glyph rendering.

Tests must not silently rewrite fixture content.

---

# 13. Acceptance Criteria

B-05 is considered complete when:

1. Taxonomy contains all 8 valid ScenarioFamily values.
2. Campaign fixture contains exactly 8 approved sample campaigns.
3. Campaign IDs and scenario-family assignments match the agreed design.
4. Link-based and direct-chat fake refund mechanisms remain distinct.
5. Blocklist fixture contains at least 28 valid synthetic entities.
6. Evaluation dataset contains exactly 100 samples across 10 groups.
7. Each group contains 7 dev and 3 test samples.
8. All referenced images exist and follow the required naming conventions.
9. Dataset validator passes.
10. Unit tests pass.
11. README documents the data format and reproducibility.
12. All sample data has been manually reviewed.
13. B-05 changes are committed and merged into `dev` according to the repository workflow.

---

# 14. Important Implementation Notes

- Preserve the original B-05 task objectives and deliverables unless they directly conflict with the current data specification.
- Do not confuse sample fixture fields with database fields.
- Do not assume every documented schema has already been implemented.
- Do not add B-12 deliverables to B-05.
- Do not change teammate-owned files.
- Do not create additional campaigns or scenario families without approval.
- Any ambiguity involving business logic, campaign relationships, or expected evaluation labels must be reported for Data Owner review.

**End of B-05 Data Specification.**