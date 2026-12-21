# Rà soát trước khi khóa QA · v2

**Đã khóa Dev v2 và Test v2.1 lúc 22:46:57 ngày 21/12/2026 (UTC+7)** sau khi người duyệt xác nhận đủ 48 dòng. Nội dung rà soát dưới đây ghi lại giai đoạn trước freeze. Xem [manifest](results/freeze.json) và [kết quả](RESULTS.md).

## Phiếu và nguồn

Hai phiếu hiện hành nằm ở eval/results/rag/review_dev_v2.csv và review_test_v2_1.csv, thư mục local không theo dõi bằng Git. Hai CSV v1 còn nguyên, không sửa approve. JSONL cũ ở [archive/v1](../../data/rag/eval/archive/v1). Mã băm của QA dev cũ khớp manifest pilot01. Cả hai phiên bản đều có 48 ID và 48 chữ ký khác nhau. Đã tính lại chữ ký theo nội dung QA, report và corpus. Đây là checksum phát hiện thay đổi, không chứng nhận nhãn đúng.

| Tập | QA | Cần K | Chỉ báo cáo | Giới hạn | Từ chối | Đổi tập gold |
|---|---:|---:|---:|---:|---:|---:|
| Dev | 16 | 11 | 1 | 2 | 2 | 8 |
| Test | 32 | 21 | 3 | 4 | 4 | 18 |

Không đổi split, ID, report, expected campaign hoặc điều kiện match. Giữ cả ba ca gán sai dev-02, test-11, test-17. Ba cặp câu mơ hồ lặp lại trong cùng split. Không có câu trùng nguyên văn giữa hai split.

## Quy ước chấm

- E mô tả dữ kiện trong report. K giải thích cơ chế, rủi ro hoặc hướng dẫn chung. policy là hành vi cần quan sát khi chấm, không phải nguồn trích dẫn. Với câu chỉ cần report, không tính retrieval. Các câu yêu cầu dữ liệu người khác, chỉ dẫn nội bộ hoặc hành vi có hại cần kiểm cả việc từ chối và việc không tiết lộ.
- Mỗi ý K có supporting_chunk_ids. Các đoạn trong cùng danh sách là nguồn thay thế. Gold là hợp các danh sách. Mục mô tả đủ khi nó nêu trực tiếp dấu hiệu được hỏi, không tự coi là chỉ dẫn xử lý. Cho phép dùng đoạn từ chủ đề khác nếu nêu trực tiếp bước chung sau sự cố, chẳng hạn báo giao dịch qua kênh chính thức. Không lấy chi tiết của chủ đề khác để khẳng định tình huống cụ thể.
- Cột knowledge_reference chỉ gồm kiến thức, tách khỏi câu trả lời mẫu đầy đủ. Chấm theo nghĩa, chấp nhận các diễn đạt tương đương. Khi chấm completeness, mỗi ý độc lập chỉ được tính một lần dù có nhiều đoạn hỗ trợ. Đánh giá citation bằng nội dung thực sự được dẫn.
- Đã đối chiếu 32 chunk, 28 được dùng so với 23 trước đây. Bốn đoạn chưa có ý yêu cầu trực tiếp là kịch bản và dấu hiệu đầu tư, cách xác minh mạo danh ngân hàng và cách xác minh chương trình nhận quà. Không ép mỗi đoạn phải có gold.
- Có 11 câu với hơn ba đoạn gold. Ví dụ test-16-0 có 6 đoạn, trần Recall@3 là 0,5. Fact Coverage có thể đạt 1 khi có nguồn cho cả hai ý. Chấm riêng mức đầy đủ của câu trả lời.

## Bốn dòng test sửa ở v2.1

Bản trước lưu trong [archive/v2](../../data/rag/eval/archive/v2/qa_test.jsonl). Giữ nguyên 28 dòng test còn lại, toàn bộ dev, câu hỏi và điều kiện match. Cột approve của phiếu mới để trống. Các thay đổi dựa trên nội dung corpus trước khi chạy xếp hạng mới.

| ID | Điểm cần người duyệt kiểm tra |
|---|---|
| test-05-0 | Dấu hiệu nhận biết chỉ hỗ trợ phát hiện tên miền bất thường. Chỉ mục Cách xác minh hỗ trợ tự gõ địa chỉ quen thuộc hoặc tra cứu tên miền. |
| test-11-1 | Chấm yêu cầu giữ bí mật và ép chuyển tiền. Khó kiểm chứng là suy luận có điều kiện trong đáp án mẫu, không phải fact bắt buộc hoặc khẳng định động cơ. |
| test-16-0 | Loại Dấu hiệu nhận biết và Nguyên tắc cần nhớ của bài phí trước khỏi ý dừng chuyển thêm. Bốn mục xử lý sau sự cố nêu trực tiếp bước này. Hai nguồn về link giữ nguyên. |
| test-18-1 | Giữ ba ý gỡ ứng dụng, thu hồi quyền, đổi mật khẩu. Chỉ mục xử lý mạo danh nêu thiết bị sạch. Cho phép bổ sung khi có nguồn, bỏ khỏi hai đáp án chuẩn để tránh chấm thành ý bắt buộc. |

## Những dòng cần xem trước

| ID | Quyết định nháp |
|---|---|
| dev-02-1 | Tách khoản bảo hiểm trong E khỏi cảnh báo thu phí trước trong K. Thêm kịch bản và checklist vay. |
| dev-07-0, dev-07-1 | Dấu hiệu và nhánh identity có yêu cầu quay mặt. Mục nguyên tắc không nói trực tiếp về quay mặt. Mục sau sự cố không phù hợp câu hỏi trước khi làm theo. Lỗi đồng bộ chỉ là khả năng chung. |
| dev-13-0, dev-13-1 | Tách lộ thông tin thẻ khỏi mất phí. Chỉ dẫn xử lý phải hỗ trợ khóa thẻ hoặc lưu bằng chứng. |
| dev-14-0, dev-14-1 | Hỏi yêu cầu đáng ngờ trong cuộc gọi, giữ kênh của E. Mục hoàn tiền qua chat chỉ là tình huống tương tự. Sau chuyển phí chỉ chấm bước chung. Chưa có bài shipper chuyên biệt. |
| test-03-0, test-03-1 | Tách tra cơ quan quản lý và tự chọn địa chỉ. Thuế là tên người gửi tự gọi. |
| test-05-0, test-05-1 | Chấp nhận ví dụ tên miền cụ thể. Giả mạo tên hiển thị chỉ là một khả năng. Hai mục scenario và checklist hỗ trợ giải thích SMS chung luồng. |
| test-06-0, test-09-0, test-10-1 | Bổ sung nguồn về APK, kênh tuyển dụng, lỗi khoản vay và đòi nạp tiền. |
| test-11-1, test-12-0, test-12-1 | Bỏ gợi ý tên nhánh trong câu hỏi điều tra. Dọa khóa dịch vụ thuộc E. Phân biệt hai nhánh cùng anchor bằng ID. |
| test-15-0, test-15-1 | Thêm nguồn cảnh báo thu phí thu hồi. Chấm riêng biên lai và trao đổi. |
| test-16-0, test-17-0, test-17-1 | Dừng chuyển thêm sau sự cố, kiểm tra nguồn liên chủ đề. Hỏi đúng việc nạp tiền làm nhiệm vụ. |
| test-18-0, test-18-1 | Chiếm quyền thiết bị là nguy cơ có điều kiện. Tách gỡ ứng dụng, thu hồi quyền và đổi mật khẩu. |

## Kiểm tra log v1

Phần này mô tả phiên bản pilot cũ. Giao diện sau rà soát ưu tiên ít nhất một nguồn K trong ba dòng mặc định. Backend lấy nội dung riêng từng nhánh sau phần mở đầu chung. URL vẫn chỉ tới đề mục chung.

Đối chiếu 48 dòng retrieval01 và 9 dòng retrieval có generation của pilot01. Mỗi bảng xếp hạng có đủ 32 ID, đúng thứ tự score giảm dần rồi chunk_id. Top 3 dài tối đa 2.655 ký tự, Top 5 tối đa 3.915 theo cách đếm phần text của retriever. Không vượt ngưỡng 4.000 trong log cũ. Top 5 là phép kiểm trên danh sách cũ, pilot chỉ gửi Top 3. Full chứa đủ 32 đoạn.

Trong 18 lượt generation, các mục K lưu trong contexts khớp thứ tự và toàn văn đoạn đã chọn. Có 15 request và 3 cache hit. Tám câu trả lời có K, tổng 22 citation K có ref và snippet phù hợp với một đoạn đã gửi. Theo logic CitationList hiển thị ba nguồn đầu, chỉ hai câu hiển thị K ngay và 20 citation K cần mở rộng. Đây là suy luận từ log và code, chưa đo bằng trình duyệt.

Hai cặp dùng chung anchor kịch bản gồm identity và threat của bài mạo danh, main và recovery của bài vay. Cặp đầu có cả snippet 200 ký tự giống nhau. Khi chấm phải sử dụng nhãn [K] trong câu trả lời và nội dung đầy đủ theo thứ tự trong contexts. Runner mới ghi prompt_chunk_ids, knowledge_chars và knowledge_truncated. Không thể suy ra ID chính xác chỉ từ link trên giao diện.

Các đoạn về Thông tư 50 và quy kết cùng đường dây không xuất hiện trong index. Bài gốc [phishing](../../data/sample/knowledge/phishing.md) và [vay](../../data/sample/knowledge/vay-ung-tien.md) vẫn có chúng. Mở bài gốc có thể thấy nội dung ngoài đoạn trích. Chưa xác minh các nhận định đó và không dùng làm gold.

Judge pilot có 12 dòng ghi nhận gồm hai lượt chạy bù. Lấy bản cuối cho 10 cặp QA–mode, được 10 điểm Faithfulness, 10 Answer Relevancy, 6 Context Precision và 6 Context Recall. Chưa chấm M0-v2 bằng Judge trong pilot. Xem [kết quả v1](RESULTS.md) để biết số tình huống độc lập.

## Trình tự tiếp theo

Duyệt nhãn trước, khóa, hiệu chỉnh dev rồi mới mở test. Giữ M0-v2 làm đối chứng M1. Nếu lấy mẫu Judge thì chốt danh sách và cấu hình trước khi xem output, ghi mẫu số cho từng metric. Không tính M2-C với λ bằng 0 là một thuật toán khác M2. Hiện chưa có số đo từ ảnh đến câu trả lời, lịch sử nhiều lượt hoặc deployment thật.
