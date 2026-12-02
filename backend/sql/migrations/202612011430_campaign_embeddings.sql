-- Vector embedding của campaign đã duyệt (B-09, kiro.md D3, D4).
-- Vùng chung: cần Teammate review trước khi merge (kiro.md §10).
--
-- Mỗi campaign có một dòng cho mỗi model embedding. Cột model và dim cho phép matcher kiểm tra
-- model đang cấu hình có khớp với vector đã lưu không. Không khớp thì bỏ so khớp vector.
-- Số chiều cố định 1024 theo voyage-4-lite. Đổi số chiều cần PR contract, vì kiểu vector(N) đổi.
--
-- Không tạo index ANN: số campaign ở mức vài chục, quét tuần tự đủ nhanh và kết quả đúng tuyệt đối.
-- Nếu số campaign tăng, thêm index hnsw trong migration mới.

CREATE TABLE campaign_embeddings (
    campaign_id  text NOT NULL REFERENCES campaigns (id) ON DELETE CASCADE,
    model        text NOT NULL,
    dim          integer NOT NULL CHECK (dim = 1024),
    embedding    vector(1024) NOT NULL,
    created_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (campaign_id, model)
);
