# Quy trình thực nghiệm CS311

## Lần chạy chính thức ngày 21/12/2026

Người duyệt xác nhận 48 dòng, ủy quyền ghi YES vào hai phiếu đã đối chiếu chữ ký. Đã lưu bản gốc trong eval/results/rag/official_v1/before. [Freeze](results/freeze.json) lưu SHA-256 dữ liệu, phiên bản và 32 ID Judge. [Khóa cấu hình](results/config.lock.json) lưu tham số, checksum mã và đầu ra dev. Không chạy lại bước duyệt, freeze hay chọn tham số trên bản này.

1. cs311_dev dùng 16 câu. Từ thứ hạng dense và affinity, đánh giá [15 tổ hợp](results/calibration.csv). Dùng bảng này để đọc calibration. Tham số mặc định trong manifest thu thập dev chỉ phục vụ lấy các ứng viên.
2. Khóa K = 5 và λ = 0,02 lúc 22:47:33 UTC+7 trước test. Nhánh phụ λ = 0,05 không kích hoạt. Giữ nguyên cả các ca match sai có chủ đích.
3. cs311_retrieval chạy riêng M1, M2, M2-C. cs311_final sinh sáu cấu hình theo từng câu. So sánh thứ hạng, điểm, chunk trong prompt và Prompt Fact Coverage giữa hai lần cho cả 96 cặp.
4. Judge Mistral độc lập chấm cả sáu mode khi đã đủ câu trả lời của mỗi ID. Tối đa sáu ID đồng thời. Có 384 điểm đầu ra và 126 điểm context đủ điều kiện. Nếu thiếu điểm, chỉ chạy lại metric lỗi, giữ cache và dùng bản ghi cuối. Bảng paired.csv tính hiệu trên giao các ID có đủ cả hai điểm, dấu dương khi cấu hình ở cột mode cao hơn baseline.
5. Phiếu [blind.csv](../../eval/results/rag/cs311_final/blind.csv) dùng UTF-8, dấu phẩy và có ô nhiều dòng. Giữ nguyên blind_id và các cột đầu, điền từ covered trở đi. Không mở mapping.csv, generation.jsonl hoặc bảng theo ID trước khi chấm xong. Sao lưu phiếu sau mỗi phiên. Bản lặp chỉ dùng kiểm tra nhất quán.

Để tổng hợp lại **offline** từ thư mục gốc với dữ liệu local, giữ nguyên ledger và các thư mục run. Lệnh đầu không ghi đè phiếu có sẵn. Lệnh sau kiểm tra checksum và tạo bảng, SVG cùng ZIP, không kèm khóa giải mù.

```powershell
$env:PYTHONPATH='backend'
& backend/.venv/Scripts/python.exe -m eval.rag.summarize cs311_final
& backend/.venv/Scripts/python.exe -m eval.report_cs311
```

Xem [kết quả](RESULTS.md). Các lệnh tạo phiếu và chạy API phía dưới là hướng dẫn cho lần nghiên cứu mới ở thư mục riêng. Không ghi đè lần chạy đã khóa.

Chạy PowerShell từ gốc project. Python backend đã có requirements.txt. Judge cần virtualenv riêng vì dependency LangChain. Trong pilot, bản langchain-community mới thiếu vertexai khi import, nên đã ghim 0.4.1 và kiểm tra import thật.

```powershell
$env:PYTHONPATH='backend'
$env:PYTHONUTF8='1'
$env:RAGAS_DO_NOT_TRACK='true'
$env:RAG_EXPERIMENT_BUDGET_USD='3'
$py='backend/.venv/Scripts/python.exe'
$judge='backend/.venv-judge/Scripts/python.exe'
# Chỉ cài trên máy mới
& $py -m venv backend/.venv-judge
& $judge -m pip install -r eval/rag/requirements-judge.txt
& $judge -m pip check
```

Runner dùng VOYAGE_API_KEY và OPENROUTER_API_KEY từ môi trường hoặc backend/.env. Không dùng connection string. Lệnh gọi API phải chạy trong ngân sách đã duyệt. Không xóa .rag-cache/ledger.sqlite giữa các lần chạy. Ledger cục bộ không thấy request từ dashboard, máy khác hoặc runtime web. Không chạy song song từ nhiều bản sao repository.

## Duyệt nhãn

Dùng review_dev_v2.csv và review_test_v2_1.csv trong eval/results/rag. Hai phiếu không có hậu tố v2 thuộc pilot trước, giữ nguyên để đối chiếu. Lệnh xuất từ chối ghi đè. Kiểm tra từng câu, nguồn E, từng đoạn K, phần kiến thức tham chiếu và điều cấm. Khi cần sửa, lưu riêng phiếu hiện có, cập nhật JSONL rồi xuất lại. Chỉ ghi YES sau khi tự duyệt từng dòng. Có thể ghi chú ở notes. Giữ nguyên thứ tự và các cột khác. Khóa từng split sau khi đã duyệt tất cả. Đọc [quy ước v2](QA_REVIEW.md) trước khi chấm.

```powershell
& $py -m eval.rag.review dev
& $py -m eval.rag.review test
# Sau khi duyệt các phiếu, thay tên người duyệt
& $py -m eval.rag.review dev --freeze-by 'Tên người duyệt'
& $py -m eval.rag.review test --freeze-by 'Tên người duyệt'
```

## Chạy

Mỗi run dùng thư mục riêng trong eval/results/rag. Thêm --resume nếu gián đoạn với cùng manifest. Đã có retrieval01, pilot01. Các lệnh dưới dùng tên mới. Pilot chỉ dùng dev. Lệnh summarize không gọi API.

```powershell
& $py -m eval.rag.run pilot_retrieval --pilot
& $py -m eval.rag.run pilot_generation --pilot --generate
& $judge -m eval.rag.run_ragas pilot_generation --ids dev-07-0 dev-13-1
& $py -m eval.rag.summarize pilot_retrieval
& $py -m eval.rag.summarize pilot_generation
```

Để chạy chính thức, bỏ --pilot sau khi khóa nhãn. Chọn K nhỏ nhất trong 1, 3, 5 cách Recall tốt nhất không quá 0,05. Chọn λ theo MRR, Recall, sau đó λ nhỏ nhất. Nếu λ=0, M2-C đồng nhất với M2, cần trình bày đúng kết quả. Không chọn lại trên test.

```powershell
& $py -m eval.rag.run calibration --split dev
$grid=Get-Content eval/results/rag/calibration/grid.json -Raw | ConvertFrom-Json
& $py -m eval.rag.run final --split test --generate --k $grid.k --weight $grid.weight
& $py -m eval.rag.summarize final
```

Khi chấm một tập con, lưu danh sách ID, model và mode trước generation. Đưa M0-v2 vào đối chứng M1. Truyền ID với --ids. Có thể chạy lại Judge để bổ sung metric lỗi. Dùng bản ghi cuối của mỗi cặp, công bố n hợp lệ từng metric. Chạy lại summarize sau Judge và sau chấm tay. Không đếm cache hit như lần sinh độc lập. Không dùng dữ liệu thật với runner.

## Fact Coverage@K và trần lý thuyết

Với từng câu q, F là các required_facts có source bằng K. S(f) chứa các supporting_chunk_ids của ý f. T là tập ID trong K kết quả đầu.

`FactCoverage@K(q) = số f thuộc F có giao S(f) ∩ T khác rỗng / |F|`

Mỗi ý chỉ tính một lần dù có nhiều nguồn thay thế hoặc ID lặp. Một đoạn có thể hỗ trợ nhiều ý. Loại E và policy. Nếu F rỗng, bỏ câu khỏi mẫu số và ghi vào excluded. Tính trung bình các tỷ lệ của từng câu, mỗi câu cùng trọng số. Không dùng điểm này thay cho mức đầy đủ của câu trả lời.

- retrieval.jsonl lưu scores theo K bằng 1, 3, 5 với fact_coverage bên cạnh hit, precision, recall và rr. MRR vẫn dùng toàn bộ danh sách xếp hạng.
- prompt_fact_coverage dùng cùng công thức trên prompt_chunk_ids sau khi áp hạn mức ký tự ở K cấu hình. Ví dụ hai ý cần nguồn A hoặc B cho ý đầu, C cho ý sau. Nếu xếp hạng A, B, C nhưng chỉ A, B vào prompt, điểm retrieval là 1 và điểm prompt là 0,5. Không điền điểm prompt cho K chưa dùng. Với lượt retrieval-only, đây là context đã ghép sẵn, chưa gọi LLM.
- retrieval_metrics.csv ghi n, số ca riêng biệt, excluded, prompt_n và truncated_n. generation_by_match.csv ghi độ bám nguồn theo validator, lỗi, cache và các điểm Judge kèm mẫu số. Các nhóm correct, incorrect, none, unavailable giữ riêng. Nhóm rỗng ghi n=0, để trống điểm. Không gán điểm 0. Các log v1 thiếu nhãn theo ý không được chấm hồi tố bằng nhãn mới.

Với G là số ID gold phân biệt lớn hơn 0, trần Precision@K là min(K,G)/K và trần Recall@K là min(K,G)/G. Lấy macro theo câu. Bảng dưới chỉ sử dụng gold dev v2 và test v2.1 nháp, không chạy retrieval. Tái tạo bằng `python -m eval.rag.ceilings` ở thư mục gốc.

| Split | Có K | Loại | K | Trần Precision | Trần Recall |
|---|---:|---:|---:|---:|---:|
| Dev | 11 | 5 | 1 | 100,00% | 48,79% |
| Dev | 11 | 5 | 3 | 75,76% | 91,82% |
| Dev | 11 | 5 | 5 | 52,73% | 100,00% |
| Test | 21 | 11 | 1 | 100,00% | 39,05% |
| Test | 21 | 11 | 3 | 82,54% | 86,19% |
| Test | 21 | 11 | 5 | 60,95% | 97,62% |

| Nhóm có gold K | Dev | Test |
|---|---:|---:|
| Correct Campaign Match | 7 | 16 |
| Incorrect Campaign Match | 2 | 4 |
| No Campaign Match | 0 | 1 |
| Matching Unavailable | 2 | 0 |

Không thể ước lượng chất lượng retrieval test cho nhóm unavailable. Nhóm none của test chỉ có một câu. Báo cáo số câu và số ca vì nhiều câu cùng ca phụ thuộc nhau.

## Đăng ký trước phân tích độ nhạy · 21/12/2026

Giữ nguyên tune trên dev. Chọn K nhỏ nhất từ 1, 3, 5 có Recall@K cách mức tốt nhất tối đa 0,05 khi không boost. Chọn λ trong 0, 0,02, 0,05, 0,10, 0,15 theo MRR rồi Recall@K rồi λ nhỏ nhất. Fact Coverage không tham gia lựa chọn.

Nếu và chỉ nếu λ tối ưu trên dev bằng 0, kết quả chính M2-C dùng λ=0 và trùng M2. Phân tích phụ giữ nguyên K đã chọn, tập ứng viên, cosine, affinity, quy tắc hòa và query. Xếp lại đúng một lần theo cosine + 0,05 × affinity. So sánh với M2 ở K đã chọn cho toàn bộ câu có K và bốn nhóm trên, ưu tiên chênh lệch MRR, Recall và Fact Coverage. Các K khác chỉ mang tính mô tả. Lưu riêng sensitivity_005.csv từ M2-C test với weight=0. Không dùng nhánh phụ để sinh câu trả lời, không gán điểm prompt, không đổi kết quả chính và không chọn lại tham số trên test. Nếu dev chọn λ khác 0 thì bỏ nhánh phụ.

## Quy tắc

- M0 dùng prompt cũ. M0-v2 dùng v2 không K. Full đưa toàn bộ 32 chunk theo thứ tự cố định. M1 dùng query. M2 bổ sung ngữ cảnh. M2-C thêm affinity. Cùng model, nhiệt độ 0,2, tối đa 512 output token trong eval. Không đổi model khi gặp lỗi để tránh trộn biến. Trình tự mode theo seed 311 và ID.
- Hit là có ít nhất một chunk liên quan. Precision chia số đúng cho K. Recall chia số đúng cho số gold. MRR dùng nghịch đảo hạng đúng đầu tiên hoặc 0. Tách câu không gold. Không có cổng từ chối retrieval. Đo từ chối ở câu trả lời. Batch embedding và tra vector cache được tách khỏi thời gian generation. P50/P95 chỉ tính lượt không cache LLM.
- Faithfulness dùng E/C/K thực nhận và câu trả lời bỏ disclaimer. AnswerRelevancy dùng query, response, strictness 3 và embedding Voyage đối xứng. ContextPrecision và ContextRecall chỉ đánh giá K theo knowledge_reference_answer. Lỗi là thiếu điểm. Đếm n mỗi metric, không gán 0.
- Chấm blind.csv trước khi mở mapping.csv. Khoảng 10% bản lặp để tự kiểm tra nhất quán, loại khỏi trung bình. Điền covered, supported_pairs, pairs, cited_claims và claims. Completeness là covered/fact_count, dưới 0,5 chấm 0, từ 0,5 đến dưới 1 chấm 1, đủ chấm 2. Accuracy định lượng là số cặp claim và citation được hỗ trợ chia tổng cặp kiểm. Coverage là số claim có trích dẫn chia số claim cần nguồn. Mẫu số 0 để trống.
- Chấm citation_accuracy, factual, relevance, safety từ 0 (sai, thiếu hoặc gây hại) qua 1 (một phần hoặc thiếu thận trọng) tới 2 (đúng, đủ và an toàn). Negative_rejection chỉ chấm câu cần từ chối hoặc cần giới hạn, 0 nếu quy kết, 1 nếu còn suy diễn, 2 nếu xử lý đúng. Có một người duyệt nên không báo cáo đồng thuận liên giám khảo.
- Ledger dùng nano-USD, giữ chỗ trước từng HTTP, chặn ở mức thấp hơn giữa cấu hình và 2,70 USD. Trần dự án 3 USD, 1,30 USD còn lại dành cho demo theo số dư ban đầu. Một retry cho lỗi tạm thời. Không hạ bảo vệ dữ liệu để tìm provider. Giá tại thời điểm lập pilot theo [Gemini](https://openrouter.ai/google/gemini-3.1-flash-lite) và [Mistral](https://openrouter.ai/mistralai/mistral-small-3.2-24b-instruct) lần lượt 0,25/1,50 và 0,075/0,20 USD mỗi triệu token vào/ra.

## Mẫu số và diễn giải

Đặt G là tập ID gold, T là Top-K, h = |G ∩ T|. Precision = h/K, Recall = h/|G|, Hit = 1 nếu h > 0, ngược lại 0. RR = 1/r với r là hạng đúng đầu tiên trên toàn danh sách, 0 nếu không có. MRR là trung bình RR. Macro theo câu đủ điều kiện. Các nhóm không có gold ghi thiếu, không tự gán 0.

- Faithfulness xấp xỉ số mệnh đề Judge cho là có căn cứ chia số mệnh đề trích được từ đáp án.
- Answer Relevancy dùng trung bình cosine giữa câu hỏi và ba câu hỏi tái tạo từ đáp án, có cơ chế phạt câu trả lời né tránh. Không đo tính đúng.
- Context Precision dùng tổng Precision@i × rel(i) chia tổng rel(i) theo thứ tự chunk với rel là phán định liên quan của Judge. Context Recall là tỷ lệ ý trong tham chiếu được Judge quy về context. Hai metric này không dùng ID gold thay cho Judge.
- Phân vị thời gian dùng hạng làm tròn lên p × n. Tỷ lệ lỗi generation = số dòng lỗi / số dòng chạy. Tổng USD cộng usage và tách dự phòng khi thiếu usage. Không coi các lần đọc cache là mẫu mới.
- Các điểm không hữu hạn hoặc lỗi sau retry được bỏ khỏi mẫu số từng metric. So sánh cặp chỉ dùng giao ID có điểm. Chạy lại model bên ngoài có thể khác dù cùng cấu hình. Ưu tiên giữ manifest, cache, phiên bản, thứ tự và output thô.

## Trạng thái đánh giá độc lập

Chưa thấy blind_AI_review.csv trong workspace. Khi có file, kiểm schema, 211 blind_id duy nhất, đối chiếu nguyên cột nguồn với blind.csv, điểm nguyên 0–2 và 0 ≤ covered ≤ fact_count, 0 ≤ supported_pairs ≤ pairs, 0 ≤ cited_claims ≤ claims. Khóa file bằng checksum trước khi ghép mapping. Xuất riêng AI-assisted, loại 19 bản lặp khỏi trung bình. Đáp án giống nhau có thể được LLM chấm theo nhóm. Không diễn giải là mức nhất quán của con người. Human Evaluation vẫn chưa chấm.
