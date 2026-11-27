# Hướng dẫn làm việc với GitHub (Bro và Teammate)

Tài liệu này dùng chung cho cả hai người và cả hai agent Kiro. Quy tắc gốc nằm ở `.kiro/steering/kiro.md` §10 và §11. Nếu có mâu thuẫn, `kiro.md` được ưu tiên.

Lệnh trong tài liệu viết cho **Windows PowerShell** (nối lệnh bằng `;`, không dùng `&&`).

---

## 1. Mô hình tổng quan

```text
main        ← luôn demo được; chỉ nhận PR từ dev; gắn tag v0.x, v1.0-submission
 └─ dev     ← nhánh tích hợp; chỉ nhận PR (squash merge)
     ├─ feature/ai-...        ← nhánh của Bro (AI)
     ├─ feature/fe-...        ← nhánh của Teammate (frontend)
     ├─ feature/be-...        ← nhánh của Teammate (backend)
     ├─ feature/contract-...  ← thay đổi hợp đồng API/schema (vùng chung)
     └─ fix/...               ← sửa lỗi nhỏ
```

- Mỗi người làm trên bản clone của riêng mình. **Hai người không bao giờ làm chung một nhánh.**
- Mọi thứ đi qua GitHub bằng nhánh và pull request (PR). Không gửi code qua chat hay file zip.
- Nhánh `feature/*` sống tối đa **1 ngày**, mỗi nhánh làm **một việc**.

---

## 2. Thiết lập một lần

### 2.1. Trưởng nhóm
1. Tạo repo **private** trên GitHub (ví dụ `aegiscam`). Thể lệ cấm chia sẻ mã nguồn cho đội khác, nên repo không được để public.
2. Vào *Settings → Collaborators* và mời người còn lại. Người kia chấp nhận lời mời qua email.
3. Tạo label: `contract`, `ai`, `fe`, `be`, `blocked`.
4. Bảo vệ nhánh (*Settings → Branches* hoặc *Rules*):
   - `main`: bắt buộc PR, không cho push trực tiếp.
   - `dev`: bắt buộc PR và CI xanh, **cho phép tự merge**, ưu tiên squash merge.
5. Bật secret scanning và push protection nếu gói GitHub cho phép.

> Lưu ý: bảo vệ nhánh ở repo private cần gói GitHub Pro hoặc Team. Sinh viên thường có Pro miễn phí qua **GitHub Student Developer Pack**. Nếu không có, cả hai vẫn làm theo đúng quy ước trong tài liệu này, chỉ là GitHub không tự chặn giúp. Khi đó đặc biệt cẩn thận với mục 8.

### 2.2. Cả hai người
```powershell
# Cài Git và GitHub CLI nếu chưa có, sau đó đăng nhập
gh auth login

git clone <url-repo> aegiscam
cd aegiscam

# Chỉ áp dụng cho repo này
git config user.name "Tên bạn"
git config user.email "email-dung-cho-github@example.com"
```
Xác nhận: `git remote -v` hiển thị đúng repo, `git branch -r` thấy `origin/main` và `origin/dev`.

---

## 3. Vòng lặp hằng ngày cho mỗi task

### Bước 1. Bắt đầu từ `dev` mới nhất
```powershell
git switch dev
git pull
```

### Bước 2. Tạo nhánh theo task
```powershell
git switch -c feature/ai-providers
```
Tên nhánh theo bảng sau:

| Người | Loại việc | Mẫu tên nhánh | Ví dụ |
|---|---|---|---|
| Bro | Mọi việc AI | `feature/ai-<việc>` | `feature/ai-providers`, `feature/ai-matching` |
| Teammate | Frontend | `feature/fe-<việc>` | `feature/fe-analysis-ui` |
| Teammate | Backend | `feature/be-<việc>` | `feature/be-blocklist-lookup` |
| Ai cũng được | Đổi hợp đồng API | `feature/contract-<việc>` | `feature/contract-analysis-schemas` |
| Ai cũng được | Sửa lỗi | `fix/<mô tả>` | `fix/upload-size-check` |
| Ai cũng được | Sự cố trên `main` | `hotfix/<mô tả>` (tách từ `main`) | `hotfix/cors-origin` |

Tên nhánh cụ thể của từng task có ghi trong `docs/tasks/BRO_TASKS.md` và `docs/tasks/TEAMMATE_TASKS.md`.

### Bước 3. Làm việc và commit thường xuyên
```powershell
git status                                   # xem đã đổi gì
git add backend/app/ai/providers/bedrock.py  # thêm file CỤ THỂ, không dùng "git add ."
git commit -m "feat(ai): add bedrock provider"
```
Quy ước commit: `loại(phạm vi): mô tả ngắn`

| Loại | Dùng khi | Ví dụ |
|---|---|---|
| `feat` | Thêm tính năng | `feat(fe): add multi-image uploader` |
| `fix` | Sửa lỗi | `fix(be): reject non-image uploads` |
| `test` | Thêm hoặc sửa test | `test(ai): add decision rules table` |
| `docs` | Tài liệu | `docs: update API contract` |
| `chore` | Cấu hình, CI, dependency | `chore: add ruff config` |

Phạm vi: `ai`, `fe`, `be`. Commit nhỏ, mỗi commit một ý.

### Bước 4. Cập nhật nhánh theo `dev` trước khi mở PR
```powershell
git fetch origin
git merge origin/dev
```
Nếu có xung đột, xem mục 6.

### Bước 5. Chạy kiểm tra cục bộ trước khi đẩy
```powershell
# Backend (cwd: backend)
ruff check .
ruff format --check .
pytest -q -m "not bedrock and not integration"

# Frontend (cwd: frontend)
npm run lint
npm run typecheck
npm run test -- --run
npm run build
```

### Bước 6. Đẩy nhánh và mở PR vào `dev`
```powershell
git push -u origin feature/ai-providers
gh pr create --base dev --fill
```
Hoặc mở PR trên giao diện web GitHub. Điền đủ mẫu PR (xem mục 4).

### Bước 7. Sau khi PR được merge
```powershell
git switch dev
git pull
git branch -d feature/ai-providers
```
Rồi bắt đầu task tiếp theo từ Bước 1.

---

## 4. Viết PR cho tốt

Mẫu PR nằm ở `.github/pull_request_template.md`. Nội dung cần có:

- **Mục đích:** PR này làm gì, thuộc task nào (`B-05`, `T-08`...).
- **Thay đổi chính:** vài gạch đầu dòng.
- **Cách kiểm tra:** lệnh đã chạy và kết quả (dán đầu ra hoặc ảnh chụp).
- **Có đụng vùng chung không?** (schema, contract, migration, `.github/`, `.env.example`, bảo mật, PII). Nếu có thì gắn label `contract` khi liên quan hợp đồng API và nhờ người kia review.
- **Bàn giao / Yêu cầu:** việc người kia cần làm tiếp, hoặc file họ sẽ dùng.
- **Dùng mock hay fake nào?** Ghi rõ nếu PR phụ thuộc artifact chưa có của người kia.
- **Không chứa:** khóa, `.env`, ảnh người dùng thật, dữ liệu nhạy cảm.

Giữ PR nhỏ: dưới khoảng 400 dòng, một mục đích, một vùng. **Không trộn frontend với AI trong một PR.**

---

## 5. Ai được merge và khi nào

| PR đụng vào | Cách merge |
|---|---|
| Vùng riêng của mình | CI xanh thì **tự squash merge vào `dev`**. |
| **Vùng chung** | **Người kia phải approve** trước khi merge. |
| `dev` → `main` | Chỉ sau smoke test. Người dùng tự bấm merge. |

**Vùng chung** gồm: `backend/app/schemas/`, `docs/API_CONTRACT.md`, `docs/contracts/`, `backend/app/ai/interfaces.py`, `backend/sql/migrations/`, `.github/`, `.env.example`, `.kiro/steering/kiro.md`, `aws/lambda_proxy/`, và mọi thay đổi liên quan **bảo mật, consent, PII**.

Vùng riêng:
- Bro: `backend/app/ai/`, `eval/`, `data/sample/{campaigns,eval,images,outbreaks,knowledge}/`, `docs/AI_DESIGN.md`, `docs/contracts/ai.md`, `backend/app/api/{assistant,contribution}.py`.
- Teammate: `frontend/`, `backend/app/{api,core,models,repositories,services}/` (trừ hai router của Bro), `backend/app/main.py`, `backend/scripts/`, `data/sample/{blocklist,geo}/`.

Quy trình review vùng chung:
1. Tác giả mở PR, gắn label, nhắn người kia.
2. Người review trả lời trong khoảng **2 giờ làm việc**. Quá hạn thì nhắn trực tiếp, **không tự merge**.
3. Người review kiểm tra: tên field và kiểu dữ liệu khớp contract, có cập nhật ví dụ JSON, test có đủ, không lộ dữ liệu nhạy cảm.
4. Chỉ merge sau khi có approve và CI xanh.

PR đổi contract (schema, ví dụ JSON, OpenAPI) phải **merge trước** PR code phụ thuộc vào nó.

---

## 6. Xử lý xung đột (conflict)

Phòng ngừa tốt hơn chữa:
- Mỗi vùng có một chủ. Đừng sửa file của người kia.
- `requirements.txt` (Teammate) và `requirements-ai.txt` (Bro) tách riêng.
- Migration SQL đặt tên theo timestamp: `YYYYMMDDHHMM_mo_ta.sql`.
- `.env.example` chia section theo người. Chỉ thêm dòng trong section của mình.
- Cập nhật nhánh theo `dev` thường xuyên.

Khi vẫn bị xung đột sau `git merge origin/dev`:
```powershell
git status                      # xem file nào đang xung đột
# Mở file, tìm các dấu <<<<<<<, =======, >>>>>>> và giữ phần đúng
git add <file-đã-sửa>
git commit                      # Git đã soạn sẵn thông điệp merge
```
- Nếu xung đột nằm ở **file của người kia**, đừng tự quyết. Hỏi họ.
- Nếu rối quá, hủy việc merge để làm lại: `git merge --abort`.
- Sau khi giải quyết, chạy lại test trước khi push.

---

## 7. Biết khi nào việc của người kia đã sẵn sàng

Task có mục "Phụ thuộc" ghi file hoặc artifact cần có trên `dev`. Kiểm tra:
```powershell
git fetch origin
git ls-tree -r origin/dev --name-only | Select-String "ai/interfaces.py"
```
- **Có rồi:** `git merge origin/dev`, rồi làm tiếp.
- **Chưa có:** dùng mock hoặc fake mà task chỉ định (MSW, `StubPipeline`, fixture), ghi rõ trong PR. Không tự viết thay file của người kia.
- **Đang bị chặn:** gắn label `blocked` vào PR hoặc issue và nhắn trực tiếp.

Việc cần người kia làm thì ghi ở mục "Bàn giao / Yêu cầu" trong PR, hoặc gắn @tên ở bình luận.

---

## 8. Những điều tuyệt đối không làm

- Push thẳng vào `main`, hoặc dùng `git push --force` (kể cả lên nhánh của mình khi chưa chắc chắn).
- Sửa file thuộc vùng của người kia.
- Commit `.env`, khóa AWS/Gemini/Supabase, ảnh người dùng thật, hay dữ liệu nhạy cảm.
- `git reset --hard` hoặc xóa nhánh của người kia.
- Merge PR vùng chung khi chưa có approve.
- Dùng `git add .` hoặc `git add -A` khi chưa xem `git status`.
- Nộp mã nguồn hay chia sẻ repo cho đội khác trong thời gian cuộc thi.

---

## 9. Xử lý các tình huống thường gặp

### 9.1. Quên `git pull` rồi mới tạo nhánh
```powershell
git fetch origin
git merge origin/dev        # đang đứng ở nhánh feature của mình
```

### 9.2. Commit nhầm vào `dev` (chưa push)
```powershell
git switch -c feature/ai-<việc>   # giữ commit lại ở nhánh mới
git switch dev
git reset --soft origin/dev       # đưa dev về giống origin, thay đổi vẫn còn ở nhánh mới
```
Kiểm tra bằng `git log --oneline -5` ở cả hai nhánh trước khi tiếp tục. Nếu không chắc, dừng lại và hỏi.

### 9.3. Muốn sửa commit cuối (chưa push)
```powershell
git commit --amend -m "feat(ai): thông điệp mới"
```
Đã push rồi thì **không** amend. Hãy tạo commit mới.

### 9.4. Đang làm dở mà phải chuyển nhánh
```powershell
git stash push -m "dang lam do"
git switch dev
# ... làm việc khác ...
git switch feature/ai-<việc>
git stash pop
```

### 9.5. CI đỏ trên PR
1. Mở tab *Checks* trên PR, xem bước nào lỗi (`ruff`, `pytest`, `eslint`, `tsc`, `build`).
2. Chạy đúng lệnh đó ở máy mình, sửa lỗi, commit và push lại. PR tự cập nhật.
3. Không tắt hay bỏ qua kiểm tra để merge.

### 9.6. Lỡ add nhầm file chưa commit
```powershell
git restore --staged <file>
```

### 9.7. Lỡ commit hoặc push khóa bí mật
Coi như **khóa đã bị lộ**, kể cả khi mới push một lúc:
1. **Thu hồi và tạo khóa mới ngay** (AWS IAM, Gemini, Supabase). Đây là bước quan trọng nhất.
2. Báo người còn lại và cập nhật khóa mới ở môi trường chạy.
3. Nhờ người dùng hướng dẫn xóa khỏi lịch sử Git. Đừng tự chạy lệnh viết lại lịch sử khi chưa thống nhất.
4. Kiểm tra `.gitignore` đã có `.env`.

### 9.8. Muốn xem người kia đã đổi gì
```powershell
git fetch origin
git log --oneline dev..origin/dev      # commit mới trên dev mà mình chưa có
git diff dev origin/dev --stat         # tóm tắt file đã đổi
```

### 9.9. Merge nhầm hoặc PR đã merge nhưng có lỗi
Không sửa lịch sử. Tạo nhánh `fix/<mô tả>` từ `dev`, sửa, mở PR như bình thường. Nếu lỗi trên `main` đã deploy, dùng `hotfix/<mô tả>` tách từ `main`, rồi merge ngược về `dev`.

---

## 10. Phát hành (`dev` → `main`)

1. Đến cuối ngày 02/12 (đóng băng tính năng): `dev` phải có CI xanh và đã được smoke test trên bản deploy.
2. Mở PR `dev` → `main`, dùng **merge commit** (không squash) để giữ lịch sử. Bro và Teammate cùng xem.
3. `[HUMAN]` Người dùng tự bấm merge, rồi gắn tag:
   ```powershell
   git switch main; git pull
   git tag v0.9
   git push origin v0.9
   ```
4. Bản nộp cuối: tag `v1.0-submission` trên `main`. Sau tag này chỉ sửa khi có lỗi nghiêm trọng và hai người đã thống nhất.

---

## 11. Từ 02/12: đóng băng tính năng

- Chỉ nhận nhánh `fix/*`, và **người kia phải duyệt**.
- Không thêm tính năng mới, không refactor.
- Mục tiêu nộp bài **trước 18:00 ngày 03/12/2026** (hạn cứng 23:59:59). Sau hạn không sửa được.

---

## 12. Dành cho agent Kiro

- Agent luôn làm trên nhánh `feature/*` hoặc `fix/*`, không bao giờ trên `main`. Nếu đang ở `main` hoặc `dev`, tạo nhánh mới trước khi sửa.
- Nếu có `gh` thì dùng `gh pr create --base dev --fill`. Nếu không, in nội dung PR để người dùng mở trên web.
- Không chạy `git push --force`, `git reset --hard`, `git clean -fd`, và không đổi cấu hình Git.
- Thêm file cụ thể bằng `git add <file>` sau khi xem `git status`. Không `git add .`.
- Dừng và hỏi người dùng ở mọi bước `[HUMAN]`: tạo repo, nhập khóa, merge `main`, nộp bài.
- Chỉ tick `[x]` trong file task sau khi có bằng chứng thật (kết quả lệnh, ảnh chụp, file) cho từng tiêu chí hoàn thành.

---

## 13. Bảng lệnh nhanh

| Mục đích | Lệnh |
|---|---|
| Lấy `dev` mới nhất | `git switch dev; git pull` |
| Tạo nhánh | `git switch -c feature/ai-<việc>` |
| Xem trạng thái | `git status` |
| Thêm file | `git add <file>` |
| Commit | `git commit -m "feat(ai): ..."` |
| Cập nhật nhánh theo `dev` | `git fetch origin; git merge origin/dev` |
| Đẩy nhánh lần đầu | `git push -u origin <tên-nhánh>` |
| Mở PR | `gh pr create --base dev --fill` |
| Xem PR của mình | `gh pr status` |
| Xem log gọn | `git log --oneline -10` |
| Hủy merge đang dở | `git merge --abort` |
| Xóa nhánh sau khi merge | `git branch -d <tên-nhánh>` |
