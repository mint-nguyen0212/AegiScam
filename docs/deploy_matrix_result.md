# Ma trận kiểm thử §9 trên bản deploy (2026-12-03 13:27 giờ Việt Nam)

Backend: `https://aegiscam-api.onrender.com`. Mẫu: tập `dev` (`data/sample/eval/dev/dev.jsonl`), dữ liệu giả lập. Script: `backend/scripts/deploy_matrix.py`. Bảng không chứa nội dung mẫu.

| # | Nhóm | Kỳ vọng | Nhận được | Kết quả | Chi tiết |
|---|---|---|---|---|---|
| 1 | Known campaign | known_campaign | known_campaign | PASS | rủi ro high; fake_recruitment; campaign cv-don-hang-nhanh (kỳ vọng cv-don-hang-nhanh); 5s |
| 2 | Campaign variant | known_campaign_variant | known_campaign | KHÁC KỲ VỌNG | rủi ro high; fake_recruitment; campaign cv-don-hang-nhanh (kỳ vọng cv-don-hang-nhanh); 9s; nhánh variant đang tắt theo cấu hình (4B) |
| 3 | Novel candidate | novel_candidate | novel_candidate | PASS | rủi ro high; bank_or_authority_impersonation; campaign - (kỳ vọng -); 9s |
| 4 | Insufficient evidence | insufficient_evidence | insufficient_evidence | PASS | rủi ro low; none_detected; campaign - (kỳ vọng -); 5s |
| 5 | Legitimate content | insufficient_evidence | insufficient_evidence | PASS | rủi ro low; none_detected; campaign - (kỳ vọng -); 5s |
| 6 | Blocklist reported | reported | reported | PASS |  |
| 7 | Blocklist pending | pending_verification | pending_verification | PASS |  |
| 8 | Blocklist missing | no_report_found | no_report_found | PASS | có lưu ý không đồng nghĩa an toàn: ĐẠT |
| 9 | Multi-evidence | known_campaign | known_campaign | PASS | rủi ro high; fake_recruitment; campaign cv-don-hang-nhanh (kỳ vọng cv-don-hang-nhanh); 11s; một report có 1 evidence văn bản và 2 evidence ảnh (kỳ vọng 1 và 2): ĐẠT; ảnh nằm ở bucket private: ĐẠT (signed 200, công khai 400) |
| 10 | Consent declined | declined (vẫn xem được kết quả) | declined; xem kết quả trước/sau: True/True | PASS |  |

Tổng: 9 PASS, 1 khác kỳ vọng, 0 FAIL (10 nhóm).
`KHÁC KỲ VỌNG` nghĩa là hệ thống chạy được và trả kết quả hợp lệ nhưng nhãn khác nhãn của tập dev; không phải lỗi hạ tầng. `FAIL` là lỗi chức năng hoặc hạ tầng.
