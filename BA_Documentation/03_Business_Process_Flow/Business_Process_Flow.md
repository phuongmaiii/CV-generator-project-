# BUSINESS PROCESS FLOW (AS-IS & TO-BE)
**Dự án:** AI Recruitment Assistant – Candidate Screening & Recommendation System  
**Phiên bản:** 1.0  
**Ngày lập:** 2026-12-15  

---

## 1. AS-IS Process (Quy trình sàng lọc CV thủ công trước khi có hệ thống)

> **Tuyên bố minh bạch (`Assumed / Not Verified`):** Repository dự án không chứa tài liệu khảo sát quy trình thực tế tại một doanh nghiệp cụ thể. Sơ đồ As-is dưới đây là **quy trình giả định chuẩn (Assumed Baseline)** mô tả cách sàng lọc CV thủ công truyền thống qua email/file thư mục nhằm làm cơ sở đối chiếu giá trị nghiệp vụ với quy trình To-be.

### 1.1. Sơ đồ Swimlane – AS-IS Process (Assumed)

```mermaid
flowchart TB
    subgraph Lane_Candidate["Lane 1: Candidate (Ứng viên)"]
        A1(["Bắt đầu: Chuẩn bị CV PDF/Word"]) --> A2["Gửi CV qua Email / Nộp trên cổng việc làm"]
        A2 --> A8(["Chờ phản hồi từ HR (không biết mức độ phù hợp)"])
    end

    subgraph Lane_HR["Lane 2: HR / Recruiter"]
        A3["Thu thập & tải CV từ nhiều nguồn vào thư mục"] --> A4["Mở từng file CV và đọc thủ công"]
        A4 --> A5["Nhập tay thông tin cơ bản vào Excel / Google Sheet"]
        A5 --> A6["Đối chiếu thủ công từng kỹ năng với JD"]
        A6 --> A7{"Đạt yêu cầu sơ loại?"}
        A7 -- "Có" --> A9["Đưa vào danh sách Shortlist & liên hệ phỏng vấn"]
        A7 -- "Không" --> A10["Loại / Lưu kho thủ công"]
    end

    A2 --> A3
    A9 --> A11(["Kết thúc vòng sàng lọc"])
    A10 --> A11
```

### 1.2. Các điểm nghẽn (Pain Points) của quy trình AS-IS
1. **Tốn công sức đọc & nhập liệu lặp lại:** HR phải mở từng file CV với bố cục khác nhau, sao chép thủ công sang bảng tính.
2. **Đánh giá mang tính chủ quan:** Không có thang điểm chuẩn hóa giữa các HR khi so sánh CV với JD.
3. **Thiếu minh bạch cho ứng viên:** Ứng viên nộp CV không nhận được phản hồi tức thì về vị trí phù hợp hoặc mức độ đáp ứng yêu cầu.
4. **Khó tái sử dụng hồ sơ:** Khi có vị trí tuyển dụng mới, HR khó lọc lại kho CV cũ theo độ phù hợp.

---

## 2. TO-BE Process (Quy trình vận hành với AI Recruitment Assistant)

> **Đối chiếu thực tế với source code:** Sơ đồ To-be dưới đây phản ánh **đúng kiến trúc thực tế (`Existing`)** tách rõ 2 luồng tương tác chính (Ứng viên tải CV nhận gợi ý việc làm; HR đăng tin tuyển dụng và xem xếp hạng ứng viên), đồng thời đánh dấu rõ các bước đang ở mức `Partially Implemented` hoặc `Proposed` (chưa triển khai trong code hiện tại).

### 2.1. Sơ đồ Swimlane – TO-BE Process (BPMN-style)

```mermaid
flowchart TB
    subgraph Lane_Cand["Lane 1: Candidate (Ứng viên)"]
        C1(["Bắt đầu: Đăng ký / Đăng nhập (CANDIDATE)"]) --> C2["Chọn và tải lên file CV PDF [Existing]"]
        C2 --> C10["Xem Dashboard hồ sơ & danh sách việc làm gợi ý (TOPCV / DEMO) [Existing]"]
        C10 --> C11{"Muốn cập nhật việc làm mới?"}
        C11 -- "Có" --> C12["Bấm 'Làm mới' (POST /refresh) [Existing]"]
        C11 -- "Không" --> C13(["Kết thúc luồng Ứng viên"])
    end

    subgraph Lane_HR["Lane 2: HR / Recruiter"]
        H1(["Đăng ký (xác thực domain) / Đăng nhập (HR) [Existing]"]) --> H2["Tạo / Quản lý Tin tuyển dụng (JD) [Existing]"]
        H2 --> H3["Mở danh sách Ứng viên xếp hạng theo AI Score [Existing]"]
        H3 --> H4["Xem chi tiết hồ sơ & nội dung CV trích xuất (Read-only) [Existing]"]
        H4 --> H5["Chỉnh sửa thông tin trích xuất & lưu Audit Log [Proposed]"]
        H5 --> H6["Đánh giá & quyết định Shortlist ứng viên (Ngoài hệ thống) [Proposed]"]
        H1 -. "Hoặc: So khớp nhanh CV + JD qua API [Partially Implemented]" .-> H7["Gửi file CV + JD text tới /api/candidates/match-jd"]
    end

    subgraph Lane_Backend["Lane 3: Spring Boot Backend & PostgreSQL"]
        B1["Xác thực Bearer Token (24h TTL) & kiểm tra file PDF không rỗng [Existing]"]
        B2{"File & Token hợp lệ?"}
        B3["Trả lỗi 400 / 401 cho Client [Existing]"]
        B4["Lưu bản ghi Candidate mới vào PostgreSQL (account_id, industry, position, cv_text) [Existing]"]
        B5["Lưu danh sách gợi ý vào bảng application_matches [Existing]"]
        B6["Tải danh sách Candidate có cv_text & gửi batch sang AI Service [Existing]"]
        B7["Trả kết quả xếp hạng giảm dần (score %) cho HR [Existing]"]
    end

    subgraph Lane_AI["Lane 4: FastAPI AI Service"]
        AI1["Đọc PDF bằng pdfplumber & kiểm tra text không rỗng [Existing]"]
        AI2{"PDF hợp lệ & có text?"}
        AI3["Trả lỗi 422 (Spring Boot bọc thành 502) [Existing]"]
        AI4["Phân loại Industry & Position: SVM -> Fallback Rule-based nếu conf < 0.3 [Existing]"]
        AI5["Trích xuất Email/Phone bằng Regex [Existing - Backend chưa lưu phone]"]
        AI6["Crawl TopCV (timeout 5s) hoặc Fallback 3 job DEMO & chấm điểm 55% TF-IDF + 45% Keyword [Existing]"]
        AI7["Chấm điểm Batch CV vs JD (tối đa 100 CV/request) [Existing]"]
    end

    %% Luồng Upload CV & Matching cho Candidate
    C2 --> B1
    B1 --> B2
    B2 -- "Không" --> B3
    B3 --> C2
    B2 -- "Có" --> AI1
    AI1 --> AI2
    AI2 -- "Không" --> AI3
    AI3 --> B3
    AI2 -- "Có" --> AI4
    AI4 --> AI5
    AI5 --> B4
    B4 --> AI6
    AI6 --> B5
    B5 --> C10
    C12 --> AI6

    %% Luồng HR Ranking & Quick Match
    H3 --> B6
    B6 --> AI7
    AI7 --> B7
    B7 --> H4
    H7 -.-> AI1
```

### 2.2. Bảng phân định trách nhiệm (RACI / Swimlane Matrix)

| Bước nghiệp vụ | Candidate | HR / Recruiter | Spring Boot & DB | FastAPI AI Service | Trạng thái |
|---|---|---|---|---|---|
| 1. Nộp CV PDF | **Thực hiện** (tải lên qua UI) | Không trực tiếp tải hộ (trừ API `/match-jd`) | Tiếp nhận `multipart/form-data` | — | `Existing` |
| 2. Kiểm tra hợp lệ file & phiên | Nhận thông báo lỗi nếu sai | Nhận thông báo lỗi nếu sai | Kiểm tra token 24h, file rỗng, đuôi `.pdf` | Kiểm tra đuôi `.pdf`, parse được text | `Existing` |
| 3. Trích xuất thông tin & phân loại | — | — | Chuyển tiếp file tới `/parse-cv` | `pdfplumber` + SVM/Rule-based + Regex contact | `Existing` |
| 4. Lưu trữ hồ sơ ứng viên | — | — | Lưu `candidates` (chưa lưu `phone`, `skills`) | Trả JSON kết quả parse | `Existing` (thiếu `phone`/`skills`) |
| 5. Rà soát & chỉnh sửa thông tin trích xuất | — | Xem chi tiết (`Existing`); Chỉnh sửa (`Proposed`) | Trả chi tiết có kiểm tra quyền `jobPostingId` | — | `Partially Implemented` / `Proposed` |
| 6. Đánh giá & Matching ứng viên | Xem danh sách job gợi ý TopCV/DEMO | Tạo JD & xem bảng xếp hạng ứng viên theo AI Score | Lưu `application_matches`; gọi batch `/match-scores` | Tính điểm `0.55*TF-IDF + 0.45*Keyword` | `Existing` |
| 7. Trả kết quả & Làm mới | Xem điểm %, bấm "Làm mới" khi cần | Xem bảng xếp hạng & bấm "Preview CV" | Trả JSON/Page cho Frontend | Xử lý lại khi có yêu cầu `/refresh` hoặc `/ranked` | `Existing` |

---

## 3. So sánh nhanh AS-IS vs TO-BE

| Tiêu chí | AS-IS (Giả định thủ công) | TO-BE (Hệ thống hiện tại) |
|---|---|---|
| Trích xuất nội dung CV | HR tự đọc từng file PDF/Word | Tự động qua `pdfplumber` + SVM/Rule-based classification |
| Lưu trữ đa vị trí | Tách thư mục thủ công, dễ trùng lặp | Mỗi lần upload tạo 1 bản ghi `Candidate` gắn `account_id` |
| Đánh giá độ phù hợp | Cảm tính, không có điểm chuẩn | Định lượng 0–100% (55% TF-IDF + 45% Keyword overlap) |
| Phản hồi cho ứng viên | Phải chờ HR liên hệ | Có ngay kết quả gợi ý việc làm & % phù hợp sau khi upload |
| Chỉnh sửa dữ liệu trích xuất | HR tự sửa trong Excel | **Gap (`Proposed`):** Cần bổ sung UI + API `PUT /api/candidates/{id}` và Audit Log |
