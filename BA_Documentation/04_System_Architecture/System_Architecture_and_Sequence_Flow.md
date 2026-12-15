# SYSTEM ARCHITECTURE & SEQUENCE FLOW
**Dự án:** AI Recruitment Assistant – Candidate Screening & Recommendation System  
**Phiên bản:** 1.0 (Xác minh trực tiếp từ source code)  
**Ngày lập:** 2026-12-15  

---

## 1. System Architecture Diagram (Kiến trúc tổng thể – `Existing`)

```mermaid
flowchart LR
    subgraph Client["Frontend Layer (Vercel / Port 5173)"]
        UI["React 19 + Vite + Ant Design 6<br/>(AuthContext, Axios Interceptor)"]
    end

    subgraph Backend["Backend Layer (Render / Port 8080)"]
        Controllers["Spring Boot 4.1.1 REST Controllers<br/>AuthController | CandidateController<br/>JobPostingController | MatchScoreController | SeederController"]
        Auth["AuthUtil<br/>(UUID Bearer Token, 24h TTL, BCrypt)"]
        Services["Services<br/>MatchingService | AiMatchingService | JobSeederService"]
        JPA["Spring Data JPA / Hibernate<br/>(HikariCP)"]
    end

    subgraph AI["AI Service Layer (Render / Port 8000)"]
        FastAPI["FastAPI (main.py)"]
        Parser["pdfplumber + Regex<br/>(/parse-cv)"]
        ML["Hybrid Classifier<br/>SVM (joblib) + Rule-based fallback<br/>(/classify/industry, /classify/position)"]
        Matcher["Matching Engine<br/>55% TF-IDF + 45% Keyword Overlap<br/>(/match-score, /match-scores)"]
        Crawler["TopCV Scraper (BeautifulSoup4)<br/>+ DEMO Fallback (/match-topcv)"]
    end

    subgraph Data["Persistence Layer (Supabase / Postgres 15)"]
        DB[("PostgreSQL<br/>accounts | candidates | job_postings<br/>match_scores | application_matches")]
    end

    subgraph Ext["External Website"]
        TopCV["topcv.vn (HTML)"]
    end

    UI -- "HTTPS JSON / Multipart<br/>Authorization: Bearer <uuid>" --> Controllers
    Controllers --> Auth
    Controllers --> Services
    Controllers --> JPA
    Services --> JPA
    JPA -- "JDBC / SQL" --> DB
    Auth -- "Lookup token" --> DB
    Controllers -- "RestTemplate<br/>(Connect 10s / Read 120s)" --> FastAPI
    Services -- "RestTemplate" --> FastAPI
    FastAPI --> Parser
    FastAPI --> ML
    FastAPI --> Matcher
    FastAPI --> Crawler
    Crawler -- "HTTP GET (timeout 5s)" --> TopCV
```

---

## 2. Sequence Diagram 1: Luồng Upload CV & Auto-Matching (`Existing`)
**Luồng chính:** `React (UploadCvForm) → Spring Boot (CandidateController) → FastAPI (/parse-cv) → PostgreSQL (candidates) → FastAPI (/match-topcv) → PostgreSQL (application_matches)`

```mermaid
sequenceDiagram
    autonumber
    actor C as Candidate (Browser)
    participant FE as React Frontend<br/>(UploadCvForm + api.js)
    participant BE as Spring Boot<br/>(CandidateController + AuthUtil)
    participant AI as FastAPI AI Service<br/>(main.py)
    participant DB as PostgreSQL<br/>(Supabase)
    participant TCV as TopCV.vn

    C->>FE: Chọn file PDF & nhấn "Tải lên"
    FE->>BE: POST /api/candidates/upload-cv<br/>Headers: Authorization: Bearer <token>, multipart/form-data<br/>Body: file, fullName, email
    BE->>BE: Kiểm tra file.isEmpty() & đuôi .pdf (lỗi -> 400)
    BE->>DB: SELECT * FROM accounts WHERE token = ?
    DB-->>BE: Account (kiểm tra role=CANDIDATE & TTL < 24h; lỗi -> 401)
    BE->>AI: POST /parse-cv (multipart/form-data: file)
    AI->>AI: Kiểm tra .pdf & không rỗng (lỗi -> 422)
    AI->>AI: pdfplumber trích xuất text (rỗng -> 422)
    AI->>AI: SVM classify industry & position<br/>(nếu conf < 0.3 -> fallback rule-based)
    AI->>AI: Regex trích xuất email & phone
    AI-->>BE: 200 OK {text, industry, industry_confidence, position, position_confidence, email, phone}
    Note over BE: Ghi đè fullName & email từ Account;<br/>KHÔNG lưu phone/skills vào DB (Gap)
    BE->>DB: INSERT INTO candidates (account_id, full_name, email, industry, position, cv_text, created_at)
    DB-->>BE: Saved Candidate (id)
    BE->>AI: POST /match-topcv {keyword: position||"IT", cv_text, candidate_id}
    AI->>TCV: GET https://www.topcv.vn/tim-viec-lam-{keyword} (timeout 5s)
    alt Crawl thành công
        TCV-->>AI: HTML danh sách job (tối đa 10 tin)
        AI->>AI: Tính điểm 0.55*TF-IDF + 0.45*Keyword (source="TOPCV")
    else Crawl lỗi / 0 kết quả
        AI->>AI: Sinh 3 tin dự phòng & tính điểm (source="DEMO")
    end
    AI-->>BE: 200 OK {status, keyword_searched, content: [{jobTitle, companyName, url, score, source}]}
    BE->>DB: DELETE FROM application_matches WHERE candidate_id = ?<br/>INSERT INTO application_matches (...)
    DB-->>BE: Saved ApplicationMatch list
    BE-->>FE: 201 Created (Candidate JSON; ẩn cvText bởi @JsonIgnore)
    FE-->>C: Toast thành công & điều hướng /candidate/matches/{id}
```

---

## 3. Sequence Diagram 2: Luồng HR Xếp Hạng Ứng Viên & Xem Chi Tiết CV (`Existing`)

```mermaid
sequenceDiagram
    autonumber
    actor HR as HR / Recruiter
    participant FE as React Frontend<br/>(HRMatchesPage / CandidateDetails)
    participant BE as Spring Boot<br/>(MatchScoreController / CandidateController)
    participant DB as PostgreSQL
    participant AI as FastAPI AI Service<br/>(/match-scores)

    HR->>FE: Mở /hr-matches/{jobPostingId}
    FE->>BE: GET /api/match/job/{jobPostingId}/ranked<br/>Header: Authorization: Bearer <token>
    BE->>DB: SELECT * FROM job_postings WHERE id = ?
    BE->>DB: AuthUtil.verifyToken -> kiểm tra role=HR & (postedBy==hr.id || sameCompany)
    alt Sai quyền / chưa đăng nhập
        BE-->>FE: 401 Unauthorized / 403 Forbidden
    end
    BE->>DB: SELECT * FROM candidates (lọc bản ghi có cv_text != blank)
    DB-->>BE: List<Candidate>
    BE->>AI: POST /match-scores<br/>{job_description: title+desc+req, candidates: [{candidate_id, cv_text}]}
    alt Số lượng CV > 100 hoặc AI lỗi
        AI-->>BE: 422 Unprocessable Entity / 5xx / Timeout
        BE-->>FE: 503 Service Unavailable ("Dịch vụ AI đang bận; vui lòng thử lại sau")
    else Thành công
        AI->>AI: Fit TF-IDF 1 lần trên JD, transform từng CV + Keyword overlap
        AI-->>BE: 200 OK {scores: [{candidate_id, match_percent}]}
        BE->>BE: Ghép score, làm tròn 1 chữ số thập phân, sắp xếp giảm dần
        BE-->>FE: 200 OK PageImpl([{matchId, candidateId, candidateName, email, score}])
    end
    HR->>FE: Nhấn "Preview CV"
    FE->>BE: GET /api/candidates/{id}?jobPostingId={jobPostingId}
    BE->>DB: Kiểm tra tồn tại Candidate & quyền HR với jobPostingId
    BE-->>FE: 200 OK {id, fullName, email, industry, position, cvText}
```

---

## 4. Chi tiết từng bước trong luồng dữ liệu chính (`React → Spring Boot → FastAPI → PostgreSQL`)

| Bước | Component thực hiện | API / Endpoint | Request Data | Response Data | Database Interaction | Auth / Authz | Error Handling |
|---|---|---|---|---|---|---|---|
| **1** | `UploadCvForm.jsx` + `api.js` | `POST /api/candidates/upload-cv` | `multipart/form-data`: `file` (PDF), `fullName`, `email` | JSON `Candidate` (`id`, `fullName`, `email`, `industry`, `position`, `createdAt`) | Không trực tiếp | Axios interceptor tự gắn `Authorization: Bearer <token>` từ `localStorage` | Chặn nếu `fileList.length === 0`; hiển thị `message.error` từ `err.response.data.error` |
| **2** | `CandidateController#uploadCv` + `AuthUtil` | `POST /api/candidates/upload-cv` | `MultipartFile file`, `String fullName`, `String email`, Header `Authorization` | `201 Created` (body: `Candidate`) | `accounts`: `findByToken(token)` kiểm tra `token_issued_at` < 24h | Bắt buộc `role == "CANDIDATE"`; bỏ qua `fullName`/`email` client gửi, lấy từ `Account` | `400` (file rỗng / sai `.pdf`), `401` (sai token/role), `504` (`ResourceAccessException`), `502` (FastAPI 4xx/5xx), `500` (`IOException`/Exception) |
| **3** | `FastAPI` (`ai-service/main.py`) | `POST /parse-cv` | `multipart/form-data`: `file` (`UploadFile`) | `200 OK`: `{text, industry, industry_confidence, position, position_confidence, email, phone}` | Không kết nối DB | **Gap:** FastAPI không có lớp xác thực nội bộ (internal API key/JWT); ai gọi trực tiếp URL Render đều gọi được | `422` nếu không phải `.pdf`, file rỗng, PDF lỗi cấu trúc, hoặc text sau `pdfplumber` rỗng |
| **4** | `CandidateRepository` (JPA) | Internal DAO | Entity `Candidate` (`accountId`, `fullName`, `email`, `industry`, `position`, `cvText`) | Entity `Candidate` có `id` tự tăng | `INSERT INTO candidates (...)` | Kế thừa từ bước 2 | Ném exception -> `500 Internal Server Error` |
| **5** | `MatchingService#refreshTopCvMatches` → FastAPI | `POST /match-topcv` | JSON `{keyword, cv_text, candidate_id}` | `200 OK`: `{status, keyword_searched, content: [{jobTitle, companyName, url, score, source}]}` | `DELETE` & `INSERT` trên `application_matches` (`@Transactional`) | Không có auth giữa Spring Boot và FastAPI (`Gap`) | Nếu crawl TopCV lỗi (timeout 5s) -> fallback 3 job `DEMO`; nếu gọi `/match-topcv` lỗi -> `MatchingService` catch & log, **không rollback** bản ghi `Candidate` |

---

## 5. Gaps & Proposed Improvements (Điểm thiếu hụt kiến trúc phát hiện từ source code)

| STT | Hạng mục | Thực trạng hiện tại (`Existing`) | Rủi ro / Hạn chế | Đề xuất cải thiện (`Proposed`) |
|---|---|---|---|---|
| **G-01** | Bảo mật liên dịch vụ (Backend → AI) | FastAPI triển khai công khai tại `cv-ai-engine.onrender.com` và **không có API key/auth**. | Bên ngoài có thể gọi trực tiếp `/parse-cv` hoặc `/match-scores` gây quá tải server miễn phí. | Bổ sung shared secret header (`X-Internal-API-Key`) hoặc triển khai mạng nội bộ private network. |
| **G-02** | Giới hạn 100 CV trên `/match-scores` | `MatchScoreController` gửi `candidateRepository.findAll()` trực tiếp tới FastAPI vốn chặn cứng `> 100` CV (`HTTP 422`). | Hệ thống HR ranking sẽ hỏng hoàn toàn (`503`) ngay khi DB có ứng viên thứ 101. | Chia nhỏ batch (chunking 50–100 CV/lần) hoặc lọc trước theo `industry`/`position` + phân trang thực sự ở server. |
| **G-03** | Thiếu Timeout ở `AiMatchingService` | `AiMatchingService` khởi tạo `new RestTemplate()` thay vì inject bean `RestTemplateConfig` (`10s/120s`). | Request `/api/candidates/match-jd` có thể treo vô hạn nếu FastAPI gặp sự cố. | Inject bean `RestTemplate` đã cấu hình timeout qua constructor. |
| **G-04** | Xử lý đồng bộ khi Upload CV | `uploadCv` gọi đồng bộ cả `/parse-cv` lẫn `/match-topcv` (có HTTP crawl TopCV 5s) trong cùng 1 request HTTP. | Thời gian phản hồi lâu, dễ chạm timeout trên môi trường cold-start. | Tách bước crawl/match TopCV sang tác vụ bất đồng bộ (`@Async` hoặc message queue). |
| **G-05** | Mất trường trích xuất & cấu hình CORS rải rác | `CandidateController` không lưu `phone` từ `/parse-cv`; `@CrossOrigin` khác nhau giữa các controller. **Verified 2026-12-15:** CORS preflight from `http://localhost:5173` still succeeds (global `CorsConfig` is merged), so this is a maintainability issue, not a functional bug. | Mất dữ liệu liên hệ (BUG-04); cấu hình CORS khó bảo trì. | Lưu `phone` vào `candidates.phone`; xóa `@CrossOrigin` rải rác, quản lý tập trung tại `CorsConfig`. |
| **G-06** | Cơ chế Auth chưa dùng Spring Security Filter | `AuthUtil.verifyToken` được gọi thủ công ở từng controller; token UUID tra DB mỗi request; chưa có Refresh Token và Logout server-side. | Dễ quên gắn kiểm tra quyền khi thêm endpoint mới (vd `GET /api/jobs` và `GET /api/jobs/{id}` hiện đang mở công khai). | Chuyển sang Spring Security Filter + JWT (Access/Refresh Token) và thêm endpoint `POST /api/auth/logout` thu hồi token. |
