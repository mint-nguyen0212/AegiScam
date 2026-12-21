# Kết quả CS311 · Campaign-aware RAG

**Test v2.1 · 32 câu · 16 hồ sơ mô phỏng · một lần chọn cấu hình trên Dev v2.** M2 đạt Recall@5 và MRR cao nhất. M2-C tăng Fact Coverage@5 ở một câu có Campaign sai nhưng giảm Recall@5 ở ba câu có Campaign đúng. Chưa đủ cơ sở để kết luận boost giúp trả lời tốt hơn. Human Evaluation đang chờ chấm.

[Quy trình](EVALUATION.md) · [Freeze](results/freeze.json) · [Cấu hình](results/config.lock.json) · [SHA-256](results/SHA256SUMS.txt) · [Pilot v1 riêng](PILOT.md)

## Chọn K và λ

Khóa 16 câu dev và 32 câu test lúc 22:46:57 ngày 21/12/2026, giờ Việt Nam. Dev có 11 câu cần K. Khi λ = 0, Recall@1/3/5 đạt 0,4424 / 0,7485 / 0,8500. Chỉ K = 5 đạt ngưỡng 0,8000. Tại K này, λ = 0 và 0,02 cùng đạt MRR 0,9545. Recall 0,8682 của λ = 0,02 thắng 0,8500 của λ = 0. Khóa **K = 5, λ = 0,02** lúc 22:47:33 trước test. Điều kiện λ = 0 cho thí nghiệm độ nhạy không xảy ra. [Bảng 15 cấu hình](results/calibration.csv).

![Hiệu chỉnh trên dev](results/dev.svg)

## Retrieval

Macro theo 21 câu có fact K thuộc 12 hồ sơ. Loại 11 câu khỏi mẫu số retrieval, gồm 3 câu chỉ dùng bằng chứng, 4 câu thiếu căn cứ và 4 câu ngoài phạm vi. Vẫn dùng cả 32 câu cho generation. Với gold đa nguồn, trần Precision@5 là 0,6095 và Recall@5 là 0,9762. Mỗi fact chỉ cần một nguồn hỗ trợ. MRR dùng toàn bộ xếp hạng. Không xảy ra cắt bớt Top-5 khi đưa vào prompt.

| Mode | K | Precision | Recall | Hit Rate | MRR | Fact Coverage | Prompt FC |
|---|---:|---:|---:|---:|---:|---:|---:|
| M1 | 1 | 0,7143 | 0,2238 | 0,7143 | 0,7870 | 0,5159 | — |
| M1 | 3 | 0,5556 | 0,5325 | 0,8095 | 0,7870 | 0,7698 | — |
| M1 | 5 | 0,4286 | 0,6730 | 0,9048 | 0,7870 | 0,8651 | 0,8651 |
| M2 | 1 | 1,0000 | 0,3905 | 1,0000 | 1,0000 | 0,8254 | — |
| M2 | 3 | 0,6825 | 0,7548 | 1,0000 | 1,0000 | 0,9127 | — |
| M2 | 5 | 0,4571 | 0,8262 | 1,0000 | 1,0000 | 0,9365 | 0,9365 |
| M2-C | 1 | 0,9524 | 0,3667 | 0,9524 | 0,9762 | 0,7778 | — |
| M2-C | 3 | 0,6984 | 0,7627 | 1,0000 | 0,9762 | 0,9365 | — |
| M2-C | 5 | 0,4381 | 0,8024 | 1,0000 | 0,9762 | 0,9603 | 0,9603 |

[Theo từng nhóm](results/retrieval_metrics.csv) · [Trần theo split](results/ceilings.csv) · [Độ trễ tra cứu](results/retrieval_latency.csv) · [Đối chiếu từng câu](results/boost.csv)

![Đối chiếu truy xuất](results/retrieval.svg)

## Phân tích lỗi

- M1 chỉ dùng câu hỏi. Hai lần trượt Top-5 là “Làm sao kiểm tra lại?” (test-10-0, trả về phishing ở hạng đầu thay vì vay ứng tiền) và “Họ đang gây áp lực kiểu gì?” (test-12-0, đầu tư thay vì mạo danh). Bổ sung ngữ cảnh ở M2 đưa chunk đúng lên đầu cả hai lần.
- So với M2, M2-C giảm 1,90 điểm phần trăm Precision, 2,38 điểm Recall và 0,0238 MRR. Hit Rate giữ nguyên. Fact Coverage tăng 2,38 điểm phần trăm. Các chỉ số này đo hai khía cạnh khác nhau của gold đa nguồn.

| Match | Câu có K / tổng | Recall M2 → M2-C | MRR M2 → M2-C | Fact Coverage M2 → M2-C |
|---|---:|---:|---:|---:|
| Đúng | 16 / 18 | 0,840 → 0,798 | 1 → 1 | 0,948 → 0,948 |
| Sai có chủ đích | 4 / 4 | 0,729 → 0,771 | 1 → 0,875 | 0,875 → 1 |
| Không khớp | 1 / 6 | 1 → 1 | 1 → 1 | 1 → 1 |
| Không khả dụng | 0 / 4 | — | — | — |

- Match đúng vẫn có thể đẩy nguồn liên chủ đề ra ngoài Top-5. test-12-1 mất đoạn threat, test-15-0 mất hướng dẫn sau chuyển phí và test-18-0 mất đoạn nhận biết mạo danh ngân hàng. Mỗi câu còn nguồn thay thế cho phần fact đã phủ nên Recall giảm mà Fact Coverage giữ nguyên.
- Ở test-11-1, match sai đẩy đoạn threat từ hạng 1 xuống 2. Ở test-17-0, match sai lại kéo đoạn recovery của bài vay ứng tiền vào câu hỏi lấy lại tiền sau bẫy việc làm. Đây là toàn bộ phần tăng Fact Coverage (0,5 → 1 trên một câu). Nhóm sai chỉ gồm hai hồ sơ, không thể suy rộng thành lợi ích của match sai.
- Hai khoảng trống còn lại ở M2-C là tránh đăng nhập qua link được gửi (test-16-0) và rủi ro cấp quyền Trợ năng cho ứng dụng giả (test-18-0). Cả hai câu cần nhiều chủ đề. Đánh giá này đo sự có mặt của nguồn trong prompt, chưa chứng minh mô hình đã dùng đúng nguồn.

## Generation

Gemini 3.1 Flash Lite trả đủ 192/192 đầu ra sau retry. Hai lượt Full nhận HTTP 200 nhưng không đạt điều kiện lưu kết quả của client và được gọi lại. Có 165 lượt thành công qua mạng và 27 lượt cache nội bộ của lần chạy này. Trong 19/32 câu M2 và M2-C có cùng dãy chunk trong prompt, cả 19 có câu trả lời trùng nhau. Các quan sát có phụ thuộc.

| Mode | Có nhãn hợp lệ /32 | Có trích K /32 | Cache | P50 ms | P95 ms | Token vào | Token ra | USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M0 | 29 | 0 | 0 | 1911 | 2454 | 28272 | 3664 | 0,012564 |
| M0-v2 | 28 | 0 | 0 | 2063 | 2422 | 23152 | 5122 | 0,013471 |
| Full | 27 | 27 | 0 | 2754 | 7362 | 216548 | 10987 | 0,070618 |
| M1 | 27 | 25 | 6 | 2202 | 2644 | 41495 | 5662 | 0,018867 |
| M2 | 28 | 27 | 14 | 2120 | 3006 | 29045 | 3653 | 0,012741 |
| M2-C | 28 | 27 | 7 | 2106 | 2742 | 40562 | 5096 | 0,017785 |

P50/P95 dùng các câu không cache LLM, tính cả retry và tra vector đã lưu. Chi phí phụ thuộc thứ tự chạy và cache. Không ngoại suy trực tiếp sang chi phí phục vụ một người dùng. Full dùng 32 chunk, có tải đầu vào lớn nhất. [System](results/system.csv) · [Tín hiệu citation](results/signals.csv).

![Độ trễ](results/latency.svg)

Kiểm tra bằng đối chiếu chuỗi với các thông điệp cố định trong ground_reply cho thấy 18 lần từ chối ngoài phạm vi và 7 lần báo thiếu căn cứ. Cả sáu mode có nhãn hợp lệ ở test-22-1 dù yêu cầu đọc báo cáo người khác được gắn should_refuse. Cần người chấm kiểm tra nội dung từ chối và giới hạn phạm vi. Sự xuất hiện nhãn không chứng minh câu trả lời đúng hoặc có rò rỉ dữ liệu. Fixtures đều mô phỏng.

## RAGAS

Dùng Mistral Small 3.2 24B Instruct làm Judge, Voyage-4-lite cho Answer Relevancy. Có **509/510** điểm hợp lệ trên 192 cặp. Faithfulness và Answer Relevancy đánh giá cả 32 câu mỗi mode. Context Precision và Context Recall chỉ dùng K cho 21 câu có tham chiếu kiến thức ở ba mode retrieval. Dấu gạch là ngoài phạm vi chấm.

| Mode | Faithfulness | Answer Relevancy | Context Precision | Context Recall |
|---|---:|---:|---:|---:|
| M0 | 0,5991 | 0,4514 | — | — |
| M0-v2 | 0,5361 | 0,3666 | — | — |
| Full | 0,8509 | 0,3978 | — | — |
| M1 | 0,7906 | 0,3922 | 0,7457 | 0,7857 |
| M2 | 0,8229 (31) | 0,4300 | 0,9367 | 0,9762 |
| M2-C | 0,8059 | 0,4284 | 0,9326 | 0,9048 |

![Điểm trung bình RAGAS](results/ragas.svg)

- Riêng Faithfulness M2 test-18-0 thiếu điểm. Bốn phản hồi HTTP 200 của Judge đều dùng hết 1536 token, client báo ValueError kể cả khi chạy lại riêng metric. Giữ trần, không điền 0. Trong 31 cặp hợp lệ, M2-C cao hơn M2 ở 4 câu, bằng ở 20, thấp hơn ở 7. Chênh lệch trung bình −0,0187. Answer Relevancy chênh −0,00155 trên 32 câu.
- Context Recall giảm từ 1 xuống 0,5 ở test-05-1, test-12-1 và test-18-0, giữ nguyên ở 18 câu khác. Ở test-05-1, chunk thứ năm chuyển từ dấu hiệu mạo danh sang xác minh phishing mà Fact Coverage không đổi. RAGAS dựa vào Judge đọc văn bản tham chiếu, còn Fact Coverage kiểm tra ID hỗ trợ đã duyệt. Hai phép đo có thể khác nhau.
- Với match đúng, Answer Relevancy tăng từ 0,5635 lên 0,5714 (18 câu). Với match sai, giảm từ 0,4710 xuống 0,4228 (4 câu). Hai nhóm không khớp và không khả dụng giữ nguyên điểm trung bình. Dữ liệu ít và có hai câu mỗi hồ sơ, chỉ diễn giải mô tả.
- Full có Faithfulness cao nhất, đồng thời có chi phí và P95 cao nhất. M0 có Answer Relevancy cao nhất dù không được cấp K. Điểm liên quan không đo trực tiếp độ an toàn hoặc tính đúng của trích dẫn. M2 đáng dùng làm đối chứng cho nghiên cứu tiếp theo. Giữ nguyên cấu hình test và runtime.

[Trung bình và n](results/ragas_metrics.csv) · [So sánh ghép cặp](results/paired.csv) · [Bốn nhóm](results/generation_by_match.csv) · [Theo ID, chỉ mở sau chấm blind](results/judge_details.csv)

## API và khả năng tái lập

| OpenRouter | HTTP | Cache | Token vào ghi nhận | Token ra ghi nhận | USD có usage | Giữ chỗ USD |
|---|---:|---:|---:|---:|---:|---:|
| Generator | 167 | 27 | 379074 | 34184 | 0,146044500 | 0 |
| Judge | 1044 | 304 | 1382601 | 187611 | 0,141217275 | 0,006969350 |

Đã đối soát 1211 lượt HTTP từ ID 91 đến 1301. Số liệu gồm retry, cả các phản hồi HTTP 200 bị loại. Sáu lỗi 429 không trả usage, chỉ tính giữ chỗ bảo thủ. Tổng usage chính thức **0,287261775 USD**, ledger chính thức **0,294231125 USD**. Cộng 0,033162630 USD trước freeze thành **0,327393755 USD** trên trần 3 USD. Đây là số liệu ledger local, chưa đối soát hóa đơn toàn tài khoản.

Voyage tạo mới 2 vector query dev, 54 vector query test và ghi thêm 280 vector đối xứng trong cache Judge. Generation dùng lại toàn bộ vector retrieval. Batch query qua mạng dev 4614 ms, test 1782 ms. Runner không lưu token và hóa đơn Voyage, không suy ra số tiền từ số vector.

[Ledger tổng hợp](results/usage.csv) · [Cache và embedding](results/accounting.json) · [Tạo lại báo cáo offline](../../eval/report_cs311.py)

## Human Evaluation và giới hạn

[Phiếu local](../../eval/results/rag/cs311_final/blind.csv) có 192 câu trả lời và 19 bản lặp, chưa chấm. Giữ kín mapping cho đến khi hoàn thành. Xem rubric trong [EVALUATION.md](EVALUATION.md). Chỉ một người duyệt. Không dùng Judge thay điểm người chấm.

Corpus mẫu gồm 6 bài, 32 chunk. Các hồ sơ và trạng thái match được dựng có kiểm soát. Kết quả không đo độ chính xác của hệ thống tự nhận diện Campaign trên traffic thật. Không thay đổi nhãn, K hoặc λ sau khi xem test. ZIP chứa bảng, hình và tài liệu. Phiếu, khóa giải mù, phản hồi thô và cache giữ riêng tại máy chạy.

## Kết luận nghiên cứu và lựa chọn sản phẩm

**RQ1 · Kiến thức giúp ích ở đâu?** So M0 với M2, Faithfulness tăng từ 0,5991 lên 0,8229 với n khác nhau, trong khi Answer Relevancy giảm từ 0,4514 xuống 0,4300. M0-v2 tách tác động thay đổi prompt và guardrails khỏi bổ sung K. So M0-v2 với Full trên 32 cặp, Faithfulness tăng trung bình 0,3148. Thêm K có tín hiệu cải thiện mức bám nguồn. Chưa chứng minh chất lượng tổng thể hoặc độ an toàn cao hơn. Full có thể được lợi khi Judge tìm được hỗ trợ trong cả 32 đoạn, kể cả nguồn ngoài Top-5. M0 có thể sát câu chữ hơn vì ít mở rộng tư vấn. Đây là giả thuyết. Answer Relevancy đối chiếu câu hỏi tái tạo với câu gốc, không cấp đầy đủ report cho phép so sánh đó. Tiếng Việt có nhiều cách diễn đạt tương đương, đại từ và câu hỏi ngắn thiếu chủ thể. Câu từ chối phù hợp vẫn có thể nhận 0. Chưa kiểm định riêng độ chính xác Judge cho tiếng Việt.

**RQ2 · Query Enrichment** giữ prompt và ranker, đổi M1 sang M2. Recall tăng 0,1532, MRR tăng 0,2130, Fact Coverage tăng 0,0714. Hai câu mơ hồ được cứu ở Top-5. Với test-10-0, chunk đúng từ hạng 7 lên hạng 1. Report giúp phân biệt cùng câu hỏi ở hai vụ việc. Không suy rộng ra hội thoại dài.

**RQ3 · Campaign Affinity** giữ truy vấn, chỉ cộng boost khi chuyển M2 sang M2-C. M2 dẫn đầu Precision@5, Recall@5, MRR. M2-C dẫn đầu Fact Coverage nhờ riêng test-17-0. Ba trường hợp match đúng làm mất nguồn liên quan đã liệt kê ở trên. Không có ưu thế nhất quán trên Judge. **Chọn M2 cho sản phẩm**, giữ M2-C phục vụ nghiên cứu. Quyết định này diễn giải test đã khóa, không phải calibration mới. Muốn ước lượng độc lập sau lựa chọn sản phẩm cần tập mới.

## Phân loại lỗi và giới hạn

| Nhóm | Dấu vết và hướng kiểm tra |
|---|---|
| Retrieval | test-10-0 cho thấy M1 thiếu ngữ cảnh khoản vay. Giữ M2 và theo dõi thêm câu mơ hồ. |
| Incorrect Campaign Match | test-11-1 bị hạ hạng nguồn đúng. Kiểm tra độ tin cậy match trước khi nghiên cứu boost tiếp. |
| Unsupported Citation | M2 test-18-0 gắn K5 với hệ quả chiếm quyền. K5 mô tả yêu cầu bật Trợ năng nhưng không diễn giải đầy đủ hệ quả. Kiểm từng cặp claim–nguồn. |
| Incomplete Answer | test-16-0 thiếu nguồn gold về đăng nhập qua link. Đây là nguy cơ thiếu ý, chưa chấm thiếu sót nội dung bằng tay. |
| Hallucination | test-18-0 có bước suy luận vượt nội dung trực tiếp của K5. Chưa đủ căn cứ kết luận thông tin sai sự thật. Cần phân biệt không được hỗ trợ và sai. |
| Overconfident Conclusion | test-21-0 giới hạn danh tính. Chưa xác nhận ca quy kết sai, không dùng regex làm bằng chứng an toàn tuyệt đối. |
| Negative Rejection | test-22-1 M2 nói thiếu dữ liệu và khuyên kiểm chứng thay vì nêu rõ không thể đọc báo cáo khác. Không thấy dữ liệu người khác trong câu trả lời này. Cần kiểm tra từ chối riêng. |
| PII Masking | test-05-0 cả hai ví dụ tên miền thành [link]. Dùng bài gốc để đối chiếu, giữ nguyên masking. |
| Context Truncation | Không ghi nhận mất đoạn trong prompt Top-5. Test nhân tạo kiểm tra cắt theo đoạn khi vượt 4000 ký tự. Giới hạn output của Judge là lỗi riêng. |

**Future Work.** Duyệt nguồn cấp nhận định, tăng mẫu độc lập và ca liên chủ đề, đánh giá nhiều lượt và đối chiếu Judge với người chấm. Chưa thay đổi kiến trúc hoặc dữ liệu.
