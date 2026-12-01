-- MVP: thêm trạng thái received cho contributions. Không sửa migration 202611301200_init.sql.
-- received = hệ thống đã tiếp nhận. Không có nghĩa là đã xác minh hoặc công khai.
-- Tên constraint là tên mặc định của PostgreSQL cho CHECK cột status trong CREATE TABLE contributions.
ALTER TABLE contributions DROP CONSTRAINT contributions_status_check;
ALTER TABLE contributions ADD CONSTRAINT contributions_status_check
    CHECK (status IN ('declined', 'received', 'pending_review', 'approved', 'rejected'));
