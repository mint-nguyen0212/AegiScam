-- T-13 (D12): đóng góp mang campaign_id và reporter_hash để dựng thống kê tổng hợp chỉ-đọc theo
-- chiến dịch x tỉnh/thành. Không sửa các migration cũ.
--
-- campaign_id lưu dạng snapshot tại thời điểm đóng góp. Không suy ra từ campaign_reports vì bảng đó
-- bị CASCADE khi report bị xóa theo chính sách giữ dữ liệu, còn contributions.report_id chuyển
-- sang NULL.
-- reporter_hash là SHA-256 (hex 64 ký tự) của reporter_token do trình duyệt tạo. Không lưu token thô.
-- Bản ghi cũ giữ stats_consent=false nên không bao giờ được đếm.
ALTER TABLE contributions
    ADD COLUMN campaign_id    text REFERENCES campaigns (id) ON DELETE SET NULL,
    ADD COLUMN reporter_hash  text CHECK (reporter_hash IS NULL OR reporter_hash ~ '^[0-9a-f]{64}$'),
    ADD COLUMN stats_consent  boolean NOT NULL DEFAULT false,
    ADD COLUMN is_sample      boolean NOT NULL DEFAULT false;

-- Chỉ mục cho truy vấn tổng hợp: chỉ các hàng đủ điều kiện được đếm.
CREATE INDEX contributions_campaign_region_idx
    ON contributions (campaign_id, region_code, created_at)
    WHERE status = 'received'
      AND stats_consent
      AND campaign_id IS NOT NULL
      AND region_code IS NOT NULL
      AND reporter_hash IS NOT NULL;
