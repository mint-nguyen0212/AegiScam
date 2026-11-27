# AegiScam

Nền tảng giúp người dùng nhận diện, tra cứu và theo dõi các kịch bản lừa đảo dựa trên bằng chứng, dữ liệu cộng đồng và AI. Dự án tham dự **MoMo Tech Contest 2026**.

> README đầy đủ (cài đặt, kiến trúc, nguồn dữ liệu, giới hạn của AI) sẽ được hoàn thiện ở task T-15 trước hạn nộp 03/12/2026.

## Trạng thái

Đang khởi tạo dự án (task T-01).

## Tài liệu dành cho đội

| Tài liệu | Nội dung |
|---|---|
| `.kiro/steering/kiro.md` | Hướng dẫn chung, quy tắc, từ vựng chuẩn, phân quyền thư mục |
| `docs/tasks/BRO_TASKS.md` | Task của Bro (AI Engineering) |
| `docs/tasks/TEAMMATE_TASKS.md` | Task của Teammate (Frontend, Backend, Tích hợp) |
| `docs/GITHUB_WORKFLOW.md` | Cách làm việc chung qua GitHub |
| `docs/TEAM_AGREEMENT.md` | Thỏa thuận nhóm |
| `.docs/` | Tài liệu gốc (handoff, hướng dẫn kỹ thuật AWS của BTC), chỉ đọc |

## Cấu trúc thư mục

```text
frontend/        Giao diện React + TypeScript
backend/         FastAPI, schema, migration, phần AI (backend/app/ai)
eval/            Công cụ đánh giá và sinh dữ liệu cho AI
data/sample/     Dữ liệu mẫu (giả lập, gắn nhãn "Dữ liệu mẫu")
docs/            Tài liệu, contract API, task
```
