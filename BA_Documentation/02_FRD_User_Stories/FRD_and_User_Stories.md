# FUNCTIONAL REQUIREMENTS DOCUMENT (FRD) & USER STORIES
**Dự án:** AI Recruitment Assistant – Candidate Screening & Recommendation System  
**Phiên bản:** 1.0 (Đối chiếu trực tiếp từ source code thực tế)  
**Ngày lập:** 2026-12-15  

---

## PHẦN A: FUNCTIONAL REQUIREMENTS DOCUMENT (FRD)

### 1. Functional Requirements Overview

| Mã FR | Tên chức năng | Vai trò sử dụng | Thành phần liên quan | Trạng thái |
|---|---|---|---|---|
| **FR-01** | Đăng ký & Đăng nhập tài khoản (có xác thực domain HR) | Candidate, HR | `Auth.jsx`, `AuthController`, `AuthUtil`, `Account` | `Existing` |
| **FR-02** | Tải lên CV PDF, Trích xuất & Phân loại tự động | Candidate | `UploadCvForm.jsx`, `CandidateController`, FastAPI `/parse-cv` | `Existing` |
| **FR-03** | Quản lý Dashboard hồ sơ đã nộp & Gợi ý việc làm TopCV | Candidate | `CandidateDashboard.jsx`, `CandidateMatches.jsx`, `MatchingService`, `MatchScoreController`, FastAPI `/match-topcv` | `Existing` |
| **FR-04** | Quản lý Tin tuyển dụng (CRUD theo công ty) | HR | `HRDashboard.jsx`, `CreateJob.jsx`, `JobPostingController`, `JobPosting` | `Existing` |
| **FR-05** | Xếp hạng ứng viên theo AI Score cho từng tin tuyển dụng | HR | `HRMatchesPage.jsx`, `MatchTable.jsx`, `MatchScoreController`, FastAPI `/match-scores` | `Existing` |
| **FR-06** | Xem chi tiết hồ sơ & nội dung CV đã trích xuất | HR, Candidate (chủ hồ sơ) | `CandidateDetails.jsx`, `CandidateController#getCandidateById` | `Existing` |
| **FR-07** | So khớp nhanh 1 file CV PDF với văn bản JD | HR | `CandidateController#matchCvWithJd`, `AiMatchingService`, FastAPI `/parse-cv` & `/match-score` | `Partially Implemented` (chỉ có Backend API, chưa có UI) |
| **FR-08** | Seed tin tuyển dụng mẫu từ nguồn ngoài | System Admin | `SeederController`, `JobSeederService` | `Partially Implemented` (yêu cầu role `ADMIN`, chưa có UI & luồng tạo Admin) |
| **FR-09** | Chỉnh sửa thông tin trích xuất CV & lưu lịch sử chỉnh sửa (Audit) | HR | Chưa triển khai | `Proposed` |

---

### 2. Chi tiết Input / Output, Business Rules, Validation Rules & System Behavior

#### FR-01: Đăng ký & Đăng nhập tài khoản (`Existing`)
- **Input:**
  - Đăng ký (`POST /api/auth/register`): `email`, `password`, `fullName`, `role` (`CANDIDATE` hoặc `HR`), `companyName` (bắt buộc nếu `role = HR`).
  - Đăng nhập (`POST /api/auth/login`): `email`, `password`.
  - Xác thực phiên (`GET /api/auth/me`): Header `Authorization: Bearer <uuid-token>`.
- **Output:**
  - Đăng ký/Đăng nhập thành công (`200 OK`): `{ token, role, accountId, email, fullName, companyName? }` (lưu ý: `/register` hiện không trả về `companyName` trong response, `/login` có trả về).
  - `/me` (`200 OK`): `AccountResponse(id, email, role, fullName, companyName)`.
- **Business Rules:**
  - **BR-AUTH-01:** Chỉ cho phép đăng ký với vai trò `CANDIDATE` hoặc `HR`.
  - **BR-AUTH-02:** Email được chuẩn hóa `trim().toLowerCase()` và phải duy nhất trên bảng `accounts`.
  - **BR-AUTH-03:** Mật khẩu được hash bằng `BCrypt.hashpw(..., BCrypt.gensalt())` trước khi lưu DB; không trả về `password` hoặc `token` trên entity khi serialize (`@JsonIgnore`).
  - **BR-AUTH-04:** Nếu `role = HR` và `companyName` thuộc danh sách xác thực domain (`FPT Software → @fpt.com.vn`, `Viettel Group → @viettel.com.vn`, `VNG Corporation → @vng.com.vn`, `Shopee Vietnam → @shopee.com`), email bắt buộc phải kết thúc bằng đúng domain tương ứng; các công ty khác trong dropdown `TOP_COMPANIES` không bị chặn domain.
  - **BR-AUTH-05:** Mỗi lần đăng nhập/đăng ký sinh UUID token mới lưu ở `accounts.token` kèm `token_issued_at`, có hiệu lực **24 giờ** (`TOKEN_TTL_HOURS = 24`). Tài khoản cũ có `token_issued_at = NULL` vẫn được chấp nhận 1 lần cho đến lần đăng nhập kế tiếp.
- **Validation Rules:**
  - Backend (`RegisterRequest`): `@NotBlank @Email` cho `email`; `@NotBlank @Size(min=6, max=50)` cho `password`; `@NotBlank @Size(max=100)` cho `fullName`; `@NotBlank` cho `role`.
  - Frontend (`Auth.jsx`): Kiểm tra bắt buộc nhập `email`, `password`, `fullName`, `companyName` (khi chọn HR). *Gap:* Frontend chưa validate độ dài tối thiểu 6 ký tự của `password` trước khi gửi lên Backend.
- **Exception Handling:**
  - Email trùng hoặc role sai hoặc HR thiếu `companyName` → `400 Bad Request`.
  - HR sai domain công ty → `403 Forbidden` kèm thông báo domain bắt buộc.
  - Sai email/mật khẩu hoặc token hết hạn/không hợp lệ → `401 Unauthorized`.

#### FR-02: Tải lên CV PDF, Trích xuất & Phân loại tự động (`Existing`)
- **Input:** `POST /api/candidates/upload-cv` (`multipart/form-data`) gồm `file` (PDF), `fullName`, `email`, và Header `Authorization: Bearer <token>`.
- **Output:** `201 Created` trả về bản ghi `Candidate` đã lưu (`id`, `fullName`, `email`, `accountId`, `industry`, `position`, `createdAt`; lưu ý `cvText` bị ẩn bởi `@JsonIgnore`).
- **Business Rules:**
  - **BR-CV-01:** Chỉ tài khoản có role `CANDIDATE` mới được gọi endpoint này.
  - **BR-CV-02:** Backend **không tin tưởng** `fullName` và `email` gửi từ form client; luôn ghi đè bằng `account.getFullName()` và `account.getEmail()` từ phiên đăng nhập.
  - **BR-CV-03:** Mỗi lần upload tạo **một bản ghi `Candidate` mới** (không ghi đè hồ sơ cũ của cùng email), cho phép 1 ứng viên ứng tuyển nhiều vị trí khác nhau.
  - **BR-CV-04:** FastAPI dùng `pdfplumber` đọc văn bản từ tất cả các trang PDF, sau đó chạy mô hình SVM (`industry_svm.joblib`, `position_svm.joblib`). Nếu `confidence < 0.3`, hệ thống tự động fallback sang bộ luật đếm từ khóa (`get_industry_rule_based`, `get_position_rule_based`, ngưỡng tối thiểu `MIN_SCORE_THRESHOLD = 2`, gán `confidence = 0.3`; không đủ ngưỡng trả về `"Chưa xác định"`).
  - **BR-CV-05:** Sau khi lưu `Candidate`, Backend lập tức gọi đồng bộ `matchingService.autoMatchForNewCandidate(saved)` để crawl TopCV theo `position` (mặc định `"IT"` nếu null) và lưu kết quả vào bảng `application_matches`.
  - **Gap thực tế:** FastAPI `/parse-cv` có trả về `email` và `phone` trích xuất bằng regex, nhưng `CandidateController` **không lưu `phone`** vào `candidates.phone`; cột `skills` và `resume_url` cũng chưa được gán giá trị.
- **Validation Rules:**
  - File không được rỗng (`file.isEmpty()` → `400 Bad Request`).
  - Tên file phải kết thúc bằng `.pdf` (không phân biệt hoa thường) ở cả Spring Boot (`400`) và FastAPI (`422`).
  - Nội dung PDF sau `pdfplumber` phải có ký tự khác khoảng trắng (`422` tại FastAPI nếu PDF rỗng/ảnh scan không có text).
- **Exception Handling:**
  - Không có/sai token hoặc không phải role `CANDIDATE` → `401 Unauthorized`.
  - FastAPI không kết nối được hoặc quá thời gian chờ (`ConnectTimeout = 10s`, `ReadTimeout = 120s`) → `504 Gateway Timeout` (`"Khong ket noi duoc dich vu AI, vui long thu lai sau"`).
  - FastAPI trả lỗi 4xx/5xx (ví dụ `422` do PDF hỏng/ảnh scan) → Spring Boot bọc lại thành `502 Bad Gateway` (`"Loi tu dich vu AI: ..."`).
  - Lỗi đọc stream file → `500 Internal Server Error`.
  - Nếu bước `autoMatchForNewCandidate` (gọi `/match-topcv`) gặp lỗi, exception được catch và log lại, **không làm fail** việc tạo bản ghi `Candidate`.

#### FR-03: Dashboard Ứng viên & Gợi ý việc làm TopCV (`Existing`)
- **Input:**
  - `GET /api/candidates/my-applications` (Header `Authorization`).
  - `GET /api/match/candidate/{candidateId}` (Header `Authorization`, optional `page`, `size`).
  - `POST /api/match/candidate/{candidateId}/refresh` (Header `Authorization`).
- **Output:**
  - Dashboard: Danh sách `CandidateApplicationDto` (`id`, `position`, `industry`, `createdAt`, `matchCount`, `topScore`) sắp xếp mới nhất trước.
  - Chi tiết gợi ý: `Page<MatchResultDto>` chứa `jobTitle`, `companyName`, `jobUrl`, `score`, `source` (`TOPCV` hoặc `DEMO`), `createdAt`.
- **Business Rules:**
  - **BR-MATCH-01:** Ứng viên chỉ được xem và làm mới kết quả của hồ sơ thuộc `account_id` của chính mình (`403 Forbidden` nếu truy cập hồ sơ người khác).
  - **BR-MATCH-02:** `GET /api/match/candidate/{candidateId}` chỉ đọc kết quả đã lưu trong `application_matches` (không tự crawl lại mỗi lần mở trang). Chỉ tự động gọi `refreshTopCvMatches` 1 lần nếu `application_matches` đang trống.
  - **BR-MATCH-03:** Công thức tính điểm tại FastAPI:
    $$\text{Final Score} = \min\big(0.55 \times \text{TF-IDF}_{\text{sqrt-scaled}} + 0.45 \times \text{KeywordOverlap}, 100.0\big)$$
  - **BR-MATCH-04:** Nếu crawl `topcv.vn` (timeout 5s) thất bại hoặc không lấy được tin nào, FastAPI trả về 3 tin giả lập với `source = "DEMO"`; Frontend hiển thị tag `"Dữ liệu minh hoạ"` kèm tooltip cảnh báo.
  - **BR-MATCH-05:** Phân loại ngưỡng hiển thị trên UI: `>= 80%` (Phù hợp cao), `50–79%` (Phù hợp trung bình), `< 50%` (Phù hợp thấp).

#### FR-04: Quản lý Tin tuyển dụng cho HR (`Existing`)
- **Input:**
  - `GET /api/jobs/hr/my-company-jobs`: Lấy toàn bộ tin của công ty HR.
  - `POST /api/jobs`: `{ title, companyName, location, deadline (yyyy-MM-dd), description, requirements }`.
  - `PUT /api/jobs/{id}`: `{ title, status, location, deadline, description, requirements }`.
  - `DELETE /api/jobs/{id}`.
- **Business Rules:**
  - **BR-JOB-01:** Khi tạo mới, Backend tự gán `postedBy = hr.getId()`, `companyName = hr.getCompanyName()` (ghi đè giá trị client gửi nếu khác) và `status = "OPEN"` nếu null.
  - **BR-JOB-02:** HR chỉ được sửa/xóa tin do chính mình đăng (`postedBy == hr.id`) **hoặc** thuộc cùng công ty (`companyName` trùng khớp không phân biệt hoa thường).
  - **BR-JOB-03:** `GET /api/jobs/hr/my-company-jobs` lọc theo `findByCompanyNameContainingIgnoreCaseOrderByIdDesc` (lấy cả tin HR tự tạo lẫn tin crawler nạp vào).
- **Validation & Gap:**
  - Frontend (`CreateJob.jsx`) bắt buộc nhập đầy đủ `title`, `companyName`, `location`, `deadline`, `description`, `requirements`.
  - *Gap Backend:* `POST /api/jobs` và `PUT /api/jobs/{id}` chưa dùng `@Valid`, không kiểm tra `title` rỗng hay `deadline` trong quá khứ ở tầng server; `PUT`/`DELETE` ném `RuntimeException` (HTTP 500) khi không tìm thấy ID thay vì `404 Not Found`.

#### FR-05 & FR-06: Xếp hạng ứng viên & Xem chi tiết CV cho HR (`Existing`)
- **Input:**
  - `GET /api/match/job/{jobPostingId}/ranked` (Header `Authorization`).
  - `GET /api/candidates/{id}?jobPostingId={jobPostingId}` (Header `Authorization`).
- **Business Rules:**
  - **BR-HR-01:** HR chỉ được xem danh sách xếp hạng và chi tiết ứng viên cho tin tuyển dụng thuộc quyền quản lý của mình/công ty mình (`403 Forbidden` nếu sai quyền).
  - **BR-HR-02:** Backend gom toàn bộ ứng viên có `cvText` không rỗng từ `candidateRepository.findAll()` và gọi batch `POST /match-scores` sang FastAPI (fit TF-IDF 1 lần trên JD, transform từng CV), trả về danh sách sắp xếp giảm dần theo `score` (làm tròn 1 chữ số thập phân).
  - **BR-HR-03:** Khi HR bấm "Preview CV", Frontend gọi `GET /api/candidates/{id}?jobPostingId={jobId}` để xác thực quyền của HR đối với job đó trước khi trả về `fullName`, `email`, `industry`, `position`, `cvText`.
- **Exception Handling & Gap:**
  - Nếu FastAPI `/match-scores` lỗi hoặc tổng số ứng viên vượt quá **100** (FastAPI trả `422`), Backend ném `503 Service Unavailable` (`"Dịch vụ AI đang bận; vui lòng thử lại sau"`).
  - Tham số `page`, `size` trên endpoint `/ranked` hiện chưa được áp dụng phân trang phía server (trả toàn bộ danh sách).

---

## PHẦN B: USER STORIES & ACCEPTANCE CRITERIA

> Tổng cộng **8 User Stories** bám sát các luồng nghiệp vụ thực tế (`Existing` / `Partially Implemented` / `Proposed`), mỗi User Story đều có Acceptance Criteria cho **3 nhóm kịch bản**: Thành công (Happy Path), Dữ liệu không hợp lệ (Invalid Data), và Lỗi hệ thống (System Error).

---

### US-01: Đăng ký tài khoản HR với xác thực domain công ty (`Existing`)
**User Story:**  
> As an **HR / Recruiter**, I want **to register an account associated with my company using my corporate email**, so that **my company's job postings are protected from unauthorized impersonation**.

**Acceptance Criteria:**
- **AC-01.1 (Thành công):**  
  - **Given** người dùng chưa có tài khoản, chọn vai trò `HR`, chọn công ty `"FPT Software"`, nhập email hợp lệ kết thúc bằng `@fpt.com.vn`, họ tên và mật khẩu từ 6–50 ký tự,  
  - **When** người dùng nhấn nút "Đăng ký" (`POST /api/auth/register`),  
  - **Then** hệ thống tạo tài khoản mới với mật khẩu mã hóa BCrypt, cấp UUID token có hạn 24h, trả về HTTP `200 OK` và thông báo đăng ký thành công.
- **AC-01.2 (Dữ liệu không hợp lệ – Sai domain hoặc trùng email):**  
  - **Given** người dùng chọn vai trò `HR` và công ty `"FPT Software"` nhưng nhập email `hr.test@gmail.com`,  
  - **When** người dùng gửi yêu cầu đăng ký,  
  - **Then** hệ thống từ chối với HTTP `403 Forbidden` và hiển thị thông báo yêu cầu email đuôi `@fpt.com.vn` (tương tự, trả về `400 Bad Request` nếu email đã tồn tại hoặc mật khẩu < 6 ký tự).
- **AC-01.3 (Lỗi hệ thống):**  
  - **Given** cơ sở dữ liệu PostgreSQL tạm thời mất kết nối hoặc Backend không phản hồi,  
  - **When** người dùng nhấn "Đăng ký",  
  - **Then** hệ thống trả về lỗi HTTP `5xx` hoặc network error, Frontend dừng trạng thái loading và hiển thị thông báo lỗi cho người dùng mà không tạo dữ liệu dở dang.

---

### US-02: Ứng viên đăng nhập và duy trì phiên làm việc an toàn (`Existing`)
**User Story:**  
> As a **Candidate**, I want **to log in with my email and password and have my session validated automatically**, so that **my uploaded CVs and match results remain private and accessible only to me**.

**Acceptance Criteria:**
- **AC-02.1 (Thành công):**  
  - **Given** ứng viên đã có tài khoản `CANDIDATE` hợp lệ,  
  - **When** ứng viên nhập đúng email và mật khẩu tại màn hình đăng nhập (`POST /api/auth/login`),  
  - **Then** hệ thống cấp UUID token mới, lưu `token_issued_at`, trả về HTTP `200 OK`, lưu token vào `localStorage` và điều hướng sang `/candidate-dashboard`.
- **AC-02.2 (Dữ liệu không hợp lệ):**  
  - **Given** ứng viên nhập sai mật khẩu hoặc để trống email/mật khẩu,  
  - **When** gửi yêu cầu đăng nhập,  
  - **Then** hệ thống trả về HTTP `401 Unauthorized` với thông báo `"Sai email hoặc mật khẩu"` và không cấp token.
- **AC-02.3 (Lỗi phiên / Hết hạn token):**  
  - **Given** token trong `localStorage` đã quá 24 giờ kể từ `token_issued_at` hoặc bị thu hồi do đăng nhập nơi khác,  
  - **When** người dùng tải lại trang (`GET /api/auth/me`) hoặc gọi API được bảo vệ,  
  - **Then** hệ thống trả về HTTP `401 Unauthorized`, Frontend xóa token khỏi `localStorage` và chuyển hướng về trang đăng nhập `/`.

---

### US-03: Ứng viên tải lên CV PDF để AI trích xuất và phân loại (`Existing`)
**User Story:**  
> As a **Candidate**, I want **to upload my PDF CV (multiple times for different target roles)**, so that **the AI system can extract my profile text, classify my industry/position, and generate job matches without overwriting my previous applications**.

**Acceptance Criteria:**
- **AC-03.1 (Thành công):**  
  - **Given** ứng viên đã đăng nhập với vai trò `CANDIDATE` và chọn một file `.pdf` chứa văn bản hợp lệ,  
  - **When** ứng viên nhấn "Tải lên" (`POST /api/candidates/upload-cv`),  
  - **Then** Spring Boot chuyển file sang FastAPI `/parse-cv`, trích xuất văn bản, phân loại `industry` & `position` (dùng SVM hoặc fallback rule-based khi confidence < 0.3), tạo **một bản ghi `Candidate` mới** gắn với `accountId`, tự động kích hoạt matching TopCV, trả về HTTP `201 Created` và chuyển hướng sang `/candidate/matches/{candidateId}`.
- **AC-03.2 (Dữ liệu không hợp lệ):**  
  - **Given** ứng viên không chọn file, chọn file rỗng (0 byte), chọn file không phải `.pdf` (vd `.docx`, `.jpg`), hoặc chọn file PDF chỉ chứa ảnh scan (không có text),  
  - **When** gửi yêu cầu upload CV,  
  - **Then** hệ thống từ chối xử lý: trả về `400 Bad Request` đối với file rỗng/sai định dạng tại Spring Boot, hoặc `502 Bad Gateway` (bọc lỗi `422` từ FastAPI) đối với PDF không trích xuất được văn bản, và không lưu bản ghi lỗi vào DB.
- **AC-03.3 (Lỗi hệ thống):**  
  - **Given** dịch vụ FastAPI AI Service bị tắt, quá tải hoặc vượt quá `ReadTimeout` (120s),  
  - **When** ứng viên tải lên file CV PDF hợp lệ,  
  - **Then** Spring Boot trả về HTTP `504 Gateway Timeout` với thông báo `"Khong ket noi duoc dich vu AI, vui long thu lai sau"` và Frontend hiển thị thông báo lỗi rõ ràng.

---

### US-04: Ứng viên xem danh sách việc làm gợi ý và làm mới kết quả (`Existing`)
**User Story:**  
> As a **Candidate**, I want **to view my saved job recommendations with transparent data source labels and manually refresh them when needed**, so that **I get consistent match scores on every visit and know whether a listing is real or demo fallback data**.

**Acceptance Criteria:**
- **AC-04.1 (Thành công):**  
  - **Given** ứng viên sở hữu hồ sơ `candidateId` đã có dữ liệu trong `application_matches`,  
  - **When** ứng viên mở `/candidate/matches/{candidateId}` (`GET /api/match/candidate/{candidateId}`),  
  - **Then** hệ thống đọc trực tiếp danh sách đã lưu (không crawl lại), sắp xếp giảm dần theo `score`, hiển thị tag `"Dữ liệu minh hoạ"` nếu `source = "DEMO"`; khi nhấn "Làm mới" (`POST .../refresh`), hệ thống crawl lại TopCV, ghi đè danh sách mới và hiển thị thông báo cập nhật thành công.
- **AC-04.2 (Dữ liệu không hợp lệ / Sai quyền):**  
  - **Given** ứng viên A cố truy cập `candidateId` thuộc về ứng viên B, hoặc `candidateId` không tồn tại,  
  - **When** gọi `GET /api/match/candidate/{candidateId}` hoặc `POST .../refresh`,  
  - **Then** hệ thống trả về `403 Forbidden` (sai quyền sở hữu) hoặc `404 Not Found` (không tồn tại).
- **AC-04.3 (Lỗi hệ thống – TopCV bị chặn/timeout):**  
  - **Given** trang `topcv.vn` không phản hồi trong 5 giây hoặc thay đổi cấu trúc HTML khiến crawler không lấy được tin thật,  
  - **When** hệ thống chạy `/match-topcv`,  
  - **Then** AI Service tự động chuyển sang 3 tin tuyển dụng dự phòng gắn nhãn `source: "DEMO"`, vẫn tính điểm phù hợp bình thường và không làm sập trang kết quả của ứng viên.

---

### US-05: HR tạo, chỉnh sửa và xóa tin tuyển dụng của công ty (`Existing`)
**User Story:**  
> As an **HR / Recruiter**, I want **to create, edit, and delete job postings for my company**, so that **I can maintain up-to-date open positions and match them against candidate CVs**.

**Acceptance Criteria:**
- **AC-05.1 (Thành công):**  
  - **Given** HR đã đăng nhập và điền đầy đủ tiêu đề, địa điểm, hạn chót (`YYYY-MM-DD`), mô tả công việc và yêu cầu kỹ năng trên trang `/create-job`,  
  - **When** HR nhấn "Lên Sóng Công Việc Này" (`POST /api/jobs`),  
  - **Then** hệ thống lưu tin tuyển dụng với `postedBy = hr.id`, `companyName = hr.companyName`, `status = "OPEN"`, trả về HTTP `200 OK` và điều hướng ngay sang `/hr-matches/{jobId}`. HR có thể sửa (`PUT /api/jobs/{id}`) hoặc xóa (`DELETE /api/jobs/{id}`) các tin thuộc công ty mình từ `/hr-dashboard`.
- **AC-05.2 (Dữ liệu không hợp lệ / Sai quyền):**  
  - **Given** người dùng là `CANDIDATE` gọi `POST /api/jobs`, hoặc HR công ty A gọi `PUT`/`DELETE` tin tuyển dụng của công ty B, hoặc bỏ trống trường bắt buộc trên UI,  
  - **Then** Frontend chặn submit khi thiếu trường bắt buộc; Backend trả về `401 Unauthorized` nếu không phải HR và `403 Forbidden` nếu khác công ty/không có quyền quản lý tin.
- **AC-05.3 (Lỗi hệ thống):**  
  - **Given** ID tin tuyển dụng không tồn tại khi gọi `PUT`/`DELETE` hoặc DB gặp lỗi kết nối,  
  - **When** HR thực hiện cập nhật/xóa,  
  - **Then** Backend trả về lỗi HTTP `500` (*Gap đã ghi nhận: nên chuyển thành `404 Not Found`*) và Frontend hiển thị `message.error(...)` mà không làm mất danh sách hiện tại trên giao diện.

---

### US-06: HR xem danh sách ứng viên xếp hạng theo AI Score và xem chi tiết CV (`Existing`)
**User Story:**  
> As an **HR / Recruiter**, I want **to view a ranked list of candidates scored against my job posting and preview each candidate's extracted CV**, so that **I can quickly shortlist the most relevant applicants**.

**Acceptance Criteria:**
- **AC-06.1 (Thành công):**  
  - **Given** HR sở hữu tin tuyển dụng `jobPostingId` và hệ thống có ứng viên đã upload CV (`cvText` không rỗng, ≤ 100 hồ sơ),  
  - **When** HR mở `/hr-matches/{jobPostingId}` (`GET /api/match/job/{jobPostingId}/ranked`) và nhấn "Preview CV" (`GET /api/candidates/{id}?jobPostingId={jobPostingId}`),  
  - **Then** hệ thống gọi batch `/match-scores` sang FastAPI, trả về bảng ứng viên sắp xếp giảm dần theo `score` (0–100%), và cho phép HR xem đầy đủ `fullName`, `email`, `industry`, `position`, `cvText` trên trang chi tiết.
- **AC-06.2 (Dữ liệu không hợp lệ / Truy cập trái phép):**  
  - **Given** HR công ty A gọi `GET /api/candidates/{id}` mà không truyền `jobPostingId` hợp lệ thuộc công ty mình, hoặc gọi `/ranked` cho job của công ty B,  
  - **When** Backend kiểm tra phân quyền,  
  - **Then** hệ thống trả về `403 Forbidden` (`"Bạn không có quyền xem hồ sơ này"` / `"Bạn không có quyền truy cập tin tuyển dụng này"`).
- **AC-06.3 (Lỗi hệ thống – Quá tải hoặc vượt giới hạn 100 CV):**  
  - **Given** FastAPI AI Service không phản hồi, hoặc tổng số ứng viên trong DB vượt quá giới hạn 100 CV của `/match-scores` (FastAPI trả `422`),  
  - **When** HR mở trang xếp hạng ứng viên,  
  - **Then** Spring Boot ghi log lỗi, trả về HTTP `503 Service Unavailable` (`"Dịch vụ AI đang bận; vui lòng thử lại sau"`) và Frontend hiển thị thông báo lỗi tải dữ liệu.

---

### US-07: HR so khớp nhanh 1 file CV bất kỳ với văn bản JD (`Partially Implemented`)
**User Story:**  
> As an **HR / Recruiter**, I want **to upload an ad-hoc CV PDF alongside a pasted Job Description and get an instant match score**, so that **I can screen external candidates without requiring them to register on the platform**.

**Acceptance Criteria:**
- **AC-07.1 (Thành công – Backend API):**  
  - **Given** HR đã xác thực gửi `POST /api/candidates/match-jd` với `cv_file` (PDF hợp lệ) và `jd_text` không rỗng,  
  - **When** `AiMatchingService` gọi tuần tự FastAPI `/parse-cv` rồi `/match-score`,  
  - **Then** hệ thống trả về `200 OK` với `{ status: "success", filename, match_score }`. *(Lưu ý: Chưa có màn hình Frontend cho tính năng này.)*
- **AC-07.2 (Dữ liệu không hợp lệ):**  
  - **Given** `cv_file` rỗng, `jd_text` trống, hoặc tài khoản gọi API không phải `HR`,  
  - **When** gửi yêu cầu đến `/api/candidates/match-jd`,  
  - **Then** hệ thống trả về `400 Bad Request` (thiếu file/JD) hoặc `401 Unauthorized` (không phải HR).
- **AC-07.3 (Lỗi hệ thống):**  
  - **Given** FastAPI không trích xuất được text từ PDF hoặc gặp lỗi khi tính điểm,  
  - **When** `AiMatchingService` xử lý yêu cầu,  
  - **Then** hệ thống trả về `500 Internal Server Error` kèm thông điệp `"Lỗi xử lý AI Engine: ..."`. *(Gap: `AiMatchingService` đang dùng `new RestTemplate()` không cấu hình timeout.)*

---

### US-08: HR rà soát và hiệu chỉnh thông tin trích xuất từ CV (`Proposed`)
**User Story:**  
> As an **HR / Recruiter**, I want **to review and edit candidate fields extracted by AI (phone, skills, industry, position) with change tracking**, so that **incorrect AI extractions can be corrected for accurate screening and used to measure HR Correction Rate**.

**Acceptance Criteria (`Proposed` – Chưa triển khai trong source code hiện tại):**
- **AC-08.1 (Thành công):**  
  - **Given** HR đang xem trang chi tiết ứng viên (`CandidateDetails`),  
  - **When** HR chỉnh sửa trường `position`, `industry`, `phone` hoặc `skills` và nhấn "Lưu" (`PUT /api/candidates/{id}` – đề xuất),  
  - **Then** hệ thống cập nhật bảng `candidates`, đồng thời ghi nhận giá trị cũ (`ai_original_value`) và giá trị mới (`hr_corrected_value`) cùng `candidate_id`, `hr_account_id`, `field_name`, `corrected_at` vào bảng audit đề xuất `candidate_field_corrections` (prototype trong schema đánh giá: `eval.hr_field_correction`, hiện chưa có dữ liệu).
- **AC-08.2 (Dữ liệu không hợp lệ):**  
  - **Given** HR nhập số điện thoại sai định dạng hoặc xóa trắng trường bắt buộc,  
  - **When** gửi yêu cầu lưu,  
  - **Then** hệ thống trả về `400 Bad Request` kèm danh sách lỗi theo từng trường và không ghi đè dữ liệu cũ.
- **AC-08.3 (Lỗi hệ thống):**  
  - **Given** giao dịch cập nhật DB thất bại giữa chừng,  
  - **When** lưu thay đổi,  
  - **Then** hệ thống rollback toàn bộ transaction (không để lệch giữa `candidates` và bảng audit) và trả về `500 Internal Server Error`.

---

## PHẦN C: TÓM TẮT CÁC GAP CHỨC NĂNG ĐÃ PHÁT HIỆN TỪ SOURCE CODE

1. **Chưa có chức năng HR chỉnh sửa thông tin ứng viên (`Proposed`):** `CandidateDetails.jsx` hiện chỉ đọc (read-only), chưa có `PUT /api/candidates/{id}`.
2. **Mất mát dữ liệu trích xuất ở Backend (`Existing Bug/Gap`):** `/parse-cv` trích xuất `phone` và `email`, nhưng `CandidateController` không lưu `phone`; cột `candidates.skills` và `candidates.resume_url` luôn `NULL`.
3. **Tính năng chưa nối Frontend (`Partially Implemented`):** `POST /api/candidates/match-jd` (HR quick match) và `POST /api/admin/seed-jobs` (Admin seed) đã có ở Backend nhưng chưa có giao diện.
4. **Lỗi điều hướng tại `RoleSelect.jsx` (`Existing Bug`):** Nút chọn vai trò gọi `navigate('/login?role=...')`, nhưng `App.jsx` chỉ khai báo route `/` chứ không có `/login`.
5. **Giới hạn mở rộng (`Technical Constraint`):** `GET /api/match/job/{id}/ranked` gửi toàn bộ `candidates` trong DB sang `/match-scores` (giới hạn 100 CV) và chưa phân trang phía server.
