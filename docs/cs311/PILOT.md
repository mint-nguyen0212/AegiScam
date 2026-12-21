# Pilot 21/12/2026 · nhãn v1 · chưa phải kết quả test

Các số liệu dưới đây gắn với data/rag/eval/archive/v1/qa_dev.jsonl. Tại thời điểm pilot, [phiếu v2](QA_REVIEW.md) chưa khóa. Không ghép output pilot với gold mới.

Kết quả local gồm eval/results/rag/retrieval01 và eval/results/rag/pilot01. Dữ liệu máy tạo, chưa được người duyệt chấm. Mục đích pilot là kiểm tra đường chạy, chi phí và phát hiện lỗi. Không có kiểm định ý nghĩa thống kê.

## Truy xuất

16 câu dev, trong đó 11 câu có gold K nháp. Năm câu không có gold không tham gia trung bình. Tính macro ở K=3, MRR trên toàn bộ 32 chunk. M2-C pilot dùng λ=0,05.

| Mode | Hit@3 | Precision@3 | Recall@3 | MRR |
|---|---:|---:|---:|---:|
| M1 | 0,818 | 0,333 | 0,727 | 0,689 |
| M2 | 0,909 | 0,424 | 0,864 | 0,795 |
| M2-C | 0,909 | 0,424 | 0,864 | 0,750 |

**RQ2.** Bổ sung ngữ cảnh chuyển từ 9 lên 10 câu có ít nhất một hit. Các tình huống có chung nguồn với corpus biên soạn nên cần kiểm tra lại trên nhãn độc lập.

**RQ3.** Có 11 câu có gold K từ 6 tình huống. So với M2, M2-C tăng RR 0,5 ở dev-13-1, giảm 0,5 ở mỗi câu dev-02-0 và dev-02-1, giữ nguyên 8 câu. Hai câu giảm cùng thuộc một tình huống cố ý ghép sai chiến dịch. Chênh MRR theo câu bằng (0,5 − 0,5 − 0,5)/11 ≈ −0,04545. Không có thay đổi Recall@3 trên từng câu.

| Điều kiện | Câu có gold K | Tình huống | MRR M2 | MRR M2-C | Recall@3 cả hai |
|---|---:|---:|---:|---:|---:|
| Match đúng | 7 | 4 | 0,786 | 0,857 | 0,929 |
| Match sai có chủ đích | 2 | 1 | 1,000 | 0,500 | 1,000 |
| Không có match | 0 | 0 | — | — | — |
| Không khả dụng | 2 | 1 | 0,625 | 0,625 | 0,500 |

Grid dev v1 chọn K=3 và λ=0 theo tie-break với 0,02. Ở λ=0,15 Recall@3 giảm còn 0,773. Chưa thể kết luận boost giúp ích. Chỉ hiệu chỉnh lại trên dev đã khóa. Nếu λ=0 thì thứ tự M2-C và M2 giống nhau. Báo cáo riêng thí nghiệm độ nhạy λ=0,05 nếu đã chọn trước.

## Generation và Judge

Generator chạy dev-07-0, dev-13-1 và dev-19-1 với 6 cấu hình. Cả 18 lượt hoàn tất. 12 lượt trong phạm vi có citation hợp lệ về cú pháp, 6 lượt ngoài phạm vi trả is_grounded=false. Chưa có điểm citation accuracy từ người chấm. M0-v2 là đối chứng prompt. Hai câu đầu được chấm bằng RAGAS 0.4.3 với Mistral và Voyage. Giá trị là trung bình hai câu mỗi cấu hình sau khi chạy bù lỗi rate limit.

| Mode | Faithfulness | Answer Relevancy | K Context Precision | K Context Recall |
|---|---:|---:|---:|---:|
| M0 | 0,633 | 0,528 | — | — |
| Full | 1,000 | 0,491 | — | — |
| M1 | 1,000 | 0,427 | 0,500 | 0,500 |
| M2 | 1,000 | 0,438 | 0,792 | 1,000 |
| M2-C | 1,000 | 0,494 | 1,000 | 1,000 |

**RQ1.** Judge chấm Faithfulness của M1 cao hơn M0 nhưng Answer Relevancy thấp hơn. Câu phụ thuộc báo cáo có thể khó đánh giá chỉ từ query và reply. Chưa chấm M0-v2 bằng Judge, chưa tách được hoàn toàn tác động của prompt.

**RQ4.** Full và M2-C có cùng điểm Faithfulness trên hai câu. Full tiêu thụ 19.091 input token qua ba request, trong khi M2 dùng 3.689 qua ba request. M2-C chỉ có một request mới vì hai lượt trùng prompt đã có cache. Không so sánh độ trễ hoặc chi phí giữa các cấu hình bằng tổng cache chưa chuẩn hóa. Xem system.csv, ragas_metrics.csv và blind.csv. Mỗi lượt Judge có thể cần nhiều request. Điểm 1,0 không đảm bảo an toàn.

## Sổ chi phí OpenRouter

| Phần | HTTP thành công | Input | Output | USD có usage |
|---|---:|---:|---:|---:|
| Gemini Generator | 15 | 31.379 | 2.311 | 0,01131125 |
| Mistral Judge | 63 | 83.482 | 10.144 | 0,00828995 |

Tổng có usage 0,01960120 USD. 12 lượt 429 thiếu usage được giữ dự phòng 0,01356143 USD. Tổng tính vào hạn mức 0,03316263 USD. Không suy ra số dư tài khoản. Không bao gồm Voyage. Báo cáo này không dùng số liệu giả định cho lượt gọi lỗi.
