# REST API DOCUMENTATION
**Dự án:** AI Recruitment Assistant – Candidate Screening & Recommendation System  
**Phiên bản:** 1.0 (Đối chiếu 100% từ source code Spring Boot & FastAPI)  
**Đặc tả máy đọc (OpenAPI 3.0.3):** Xem file [openapi.yaml](./openapi.yaml) – 23 paths / 26 operations, matching the 20 Spring Boot mappings + 6 FastAPI routes in source (re-counted 2026-12-15)  
**Postman Collection v2.1:** Xem file [AI_Recruitment_Assistant.postman_collection.json](./AI_Recruitment_Assistant.postman_collection.json) (đầy đủ 26 operations, sẵn biến môi trường `baseUrl`, `aiBaseUrl`, `token`, `hrToken`)  

> **Lưu ý xác minh:** Toàn bộ endpoint, header, request/response schema, mã lỗi và timeout dưới đây được trích xuất trực tiếp từ source code (`backend-service` và `ai-service`). Runtime behaviour of the main endpoints was verified on a local stack on 2026-12-15 – see [Test_Cases_and_UAT.md](../07_Testing_UAT/Test_Cases_and_UAT.md). Confirmed deviations: `PUT /api/jobs/{id}` with unknown id returns **500** (BUG-07); `GET /api/match/job/{id}/ranked` returns **503** when > 100 candidates exist (BUG-03). Endpoints not exercised at runtime: `POST /api/candidates/match-jd`, `POST /api/match/{candidateId}/{jobPostingId}`, `GET /api/match/job/{jobPostingId}`, `GET /api/jobs/hr/{hrId}/my-jobs`, `POST /api/admin/seed-jobs` (**Not Verified**).

---

## 1. Base URLs & Quy ước chung

| Service | Local URL | Production URL (theo `README.md` / `api.js`) | Cơ chế xác thực |
|---|---|---|---|
| **Spring Boot Backend** | `http://localhost:8080` | `https://cv-generator-project.onrender.com` | `Authorization: Bearer <uuid-token>` (TTL 24h, tra DB qua `AuthUtil`) |
| **FastAPI AI Service** | `http://localhost:8000` | `https://cv-ai-engine.onrender.com` | **Không có xác thực (`Gap`)** |

**Timeout mặc định:**
- **Axios Frontend (`api.js`):** `timeout: 0` (không giới hạn thời gian chờ phía trình duyệt).
- **Spring Boot `RestTemplateConfig`:** `ConnectTimeout = 10,000ms` (10s), `ReadTimeout = 120,000ms` (120s) — dùng cho `CandidateController`, `MatchingService`, `MatchScoreController`.
- **Spring Boot `AiMatchingService`:** dùng `new RestTemplate()` (không cấu hình timeout — `Gap`).
- **FastAPI TopCV Crawler:** `requests.get(..., timeout=5)` (5s).

---

## 2. Danh mục API – Spring Boot Backend (`/api/**`)

### 2.1. Authentication APIs (`AuthController`)

#### 1) `POST /api/auth/register` (`Existing`)
- **Purpose:** Đăng ký tài khoản mới (`CANDIDATE` hoặc `HR`, kiểm tra domain email với 4 công ty xác thực).
- **Headers:** `Content-Type: application/json`
- **Request Body:**
  ```json
  {
    "email": "hr@fpt.com.vn",
    "password": "secret123",
    "fullName": "Nguyen Van A",
    "role": "HR",
    "companyName": "FPT Software"
  }
  ```
- **Response Body (`200 OK`):**
  ```json
  {
    "token": "uuid-string",
    "role": "HR",
    "accountId": 1,
    "email": "hr@fpt.com.vn",
    "fullName": "Nguyen Van A"
  }
  ```
  *(Ghi chú: `/register` hiện không trả về trường `companyName` trong response, khác với `/login`.)*
- **Validation Rules:** `email` (`@NotBlank @Email`, unique), `password` (`@NotBlank @Size(min=6, max=50)`), `fullName` (`@NotBlank @Size(max=100)`), `role` (`CANDIDATE` hoặc `HR`), `companyName` (bắt buộc nếu `role=HR`; bắt buộc khớp domain với `FPT Software`, `Viettel Group`, `VNG Corporation`, `Shopee Vietnam`).
- **HTTP Status & Error Codes:**
  - `200 OK`: Đăng ký thành công.
  - `400 Bad Request`: Validation fail, role không hợp lệ, email đã tồn tại (`{"message": "Email đã tồn tại"}`), hoặc HR thiếu công ty (`{"message": "HR phải chọn công ty"}`).
  - `403 Forbidden`: Email HR không khớp domain công ty (`{"message": "Đăng ký từ chối: HR của ..."}`).
- **Failure Handling:** Lỗi DB trả về `500 Internal Server Error`.

#### 2) `POST /api/auth/login` (`Existing`)
- **Purpose:** Đăng nhập và cấp UUID token mới (hạn 24h).
- **Headers:** `Content-Type: application/json`
- **Request Body:** `{"email": "user@example.com", "password": "secret123"}`
- **Response Body (`200 OK`):**
  ```json
  {
    "token": "uuid-string",
    "role": "CANDIDATE",
    "accountId": 2,
    "email": "user@example.com",
    "fullName": "Tran Thi B",
    "companyName": null
  }
  ```
- **Validation & Error Codes:** `401 Unauthorized` (`{"message": "Sai email hoặc mật khẩu"}`) khi thiếu email/password, email không tồn tại, hoặc sai BCrypt hash.

#### 3) `GET /api/auth/me` (`Existing`)
- **Purpose:** Kiểm tra token hiện tại và lấy thông tin tài khoản.
- **Headers:** `Authorization: Bearer <token>`
- **Response Body (`200 OK`):** `{"id": 2, "email": "...", "role": "CANDIDATE", "fullName": "...", "companyName": null}`
- **Error Codes:** `401 Unauthorized` (body rỗng) nếu thiếu header, sai token hoặc token quá 24h.

---

### 2.2. Candidate & CV Management APIs (`CandidateController`)

#### 4) `POST /api/candidates/upload-cv` (`Existing`)
- **Purpose:** Ứng viên tải lên file CV PDF, gọi FastAPI `/parse-cv` trích xuất + phân loại, lưu bản ghi `Candidate` mới và tự động gọi `/match-topcv` lưu vào `application_matches`.
- **Headers:** `Authorization: Bearer <token>`, `Content-Type: multipart/form-data`
- **Request Parameters (Form Data):**
  - `file` (File, required): File CV định dạng `.pdf`.
  - `fullName` (String, required bởi `@RequestParam` nhưng Backend ghi đè bằng `account.fullName`).
  - `email` (String, required bởi `@RequestParam` nhưng Backend ghi đè bằng `account.email`).
- **Response Body (`201 Created`):**
  ```json
  {
    "id": 15,
    "fullName": "Tran Thi B",
    "email": "user@example.com",
    "accountId": 2,
    "phone": null,
    "skills": null,
    "resumeUrl": null,
    "createdAt": "2026-12-15T10:30:00",
    "industry": "INFORMATION-TECHNOLOGY",
    "position": "Backend Developer"
  }
  ```
  *(Lưu ý: `cvText` bị ẩn bởi `@JsonIgnore`; `phone`, `skills`, `resumeUrl` hiện luôn `null`.)*
- **Validation Rules:** File không rỗng; tên file kết thúc bằng `.pdf`; tài khoản phải có role `CANDIDATE`.
- **HTTP Status & Error Codes:**
  - `201 Created`: Tạo hồ sơ thành công.
  - `400 Bad Request`: `{"error": "File rỗng, vui lòng chọn file CV"}` hoặc `{"error": "Chỉ chấp nhận file PDF"}`.
  - `401 Unauthorized`: `{"error": "Bạn phải đăng nhập bằng tài khoản ứng viên"}`.
  - `502 Bad Gateway`: FastAPI trả lỗi 4xx/5xx (vd `422` do PDF hỏng/không có text) → `{"error": "Loi tu dich vu AI: ..."}`.
  - `504 Gateway Timeout`: `ResourceAccessException` (FastAPI không phản hồi hoặc quá `ReadTimeout = 120s`) → `{"error": "Khong ket noi duoc dich vu AI, vui long thu lai sau"}`.
  - `500 Internal Server Error`: Lỗi `IOException` hoặc lỗi không xác định.
- **Timeout / Failure Handling:** Nếu bước auto-match TopCV phía sau gặp lỗi, lỗi chỉ được ghi log; API vẫn trả `201 Created` với hồ sơ `Candidate` đã lưu.

#### 5) `GET /api/candidates/my-applications` (`Existing`)
- **Purpose:** Lấy danh sách các lần nộp CV (hồ sơ ứng tuyển) của ứng viên đang đăng nhập cho Candidate Dashboard.
- **Headers:** `Authorization: Bearer <token>` (role `CANDIDATE`).
- **Response Body (`200 OK`):**
  ```json
  [
    {
      "id": 15,
      "position": "Backend Developer",
      "industry": "INFORMATION-TECHNOLOGY",
      "createdAt": "2026-12-15T10:30:00",
      "matchCount": 10,
      "topScore": 74.5
    }
  ]
  ```
- **Error Codes:** `401 Unauthorized` nếu không phải `CANDIDATE` hợp lệ.

#### 6) `GET /api/candidates/{id}` (`Existing`)
- **Purpose:** Xem chi tiết hồ sơ ứng viên kèm `cvText` đã trích xuất.
- **Headers:** `Authorization: Bearer <token>`
- **Path & Query Params:**
  - `id` (Path, Long, required): ID hồ sơ `Candidate`.
  - `jobPostingId` (Query, Long, optional): Bắt buộc phải truyền khi người gọi là `HR` để xác minh quyền sở hữu tin tuyển dụng.
- **Response Body (`200 OK`):**
  ```json
  {
    "id": 15,
    "fullName": "Tran Thi B",
    "email": "user@example.com",
    "industry": "INFORMATION-TECHNOLOGY",
    "position": "Backend Developer",
    "cvText": "Full extracted text..."
  }
  ```
- **Error Codes:**
  - `404 Not Found`: `{"error": "Không tìm thấy ứng viên với ID = ..."}`.
  - `403 Forbidden`: `{"error": "Bạn không có quyền xem hồ sơ này"}` (chú ý: ngay cả khi thiếu token, endpoint này trả `403` thay vì `401`).

#### 7) `POST /api/candidates/match-jd` (`Partially Implemented` – chưa có Frontend UI)
- **Purpose:** Cho phép HR gửi trực tiếp 1 file CV PDF + văn bản JD để tính điểm phù hợp tức thì mà không lưu DB.
- **Headers:** `Authorization: Bearer <token>` (role `HR`), `Content-Type: multipart/form-data`
- **Request Parameters (Form Data):** `cv_file` (File PDF, required), `jd_text` (String, required).
- **Response Body (`200 OK`):** `{"status": "success", "filename": "cv.pdf", "match_score": 68.4}`
- **Validation & Error Codes:** `400 Bad Request` (thiếu file hoặc `jd_text` rỗng), `401 Unauthorized` (không phải HR), `500 Internal Server Error` (lỗi AI Engine).
- **Timeout / Failure Handling:** `AiMatchingService` gọi tuần tự `/parse-cv` → `/match-score` bằng `new RestTemplate()` (**Gap:** chưa có timeout).

---

### 2.3. Matching APIs (`MatchScoreController`)

#### 8) `GET /api/match/candidate/{candidateId}` (`Existing`)
- **Purpose:** Lấy danh sách việc làm gợi ý đã lưu (`application_matches`) cho 1 hồ sơ ứng viên. Nếu chưa có bản ghi nào, tự động gọi `refreshTopCvMatches` 1 lần.
- **Headers:** `Authorization: Bearer <token>` (role `CANDIDATE`, chủ sở hữu `candidateId`).
- **Query Params:** `page` (default `0`), `size` (default `20`) — *Gap: tham số nhận vào nhưng hiện không thực hiện phân trang ở server*.
- **Response Body (`200 OK`):** Spring `Page<MatchResultDto>` với mảng `content`:
  ```json
  {
    "content": [
      {
        "matchId": 101,
        "candidateId": 15,
        "candidateName": "Tran Thi B",
        "jobTitle": "Backend Developer (Java/Spring Boot)",
        "companyName": "FPT Software",
        "jobUrl": "https://www.topcv.vn/...",
        "score": 74.5,
        "createdAt": "2026-12-15T10:30:05",
        "source": "TOPCV"
      }
    ],
    "totalElements": 10
  }
  ```
- **Error Codes:** `401 Unauthorized`, `403 Forbidden`, `404 Not Found`.

#### 9) `POST /api/match/candidate/{candidateId}/refresh` (`Existing`)
- **Purpose:** Chủ động crawl lại TopCV và cập nhật bảng `application_matches` cho hồ sơ `candidateId`.
- **Headers:** `Authorization: Bearer <token>` (role `CANDIDATE`, chủ sở hữu).
- **Response Body (`200 OK`):** Giống `GET /api/match/candidate/{candidateId}`.
- **Error Codes:** `401`, `403`, `404`.

#### 10) `GET /api/match/job/{jobPostingId}/ranked` (`Existing`)
- **Purpose:** Xếp hạng toàn bộ ứng viên có `cvText` giảm dần theo AI Score đối với 1 tin tuyển dụng của HR.
- **Headers:** `Authorization: Bearer <token>` (role `HR`, chủ job hoặc cùng công ty).
- **Query Params:** `page` (default `0`), `size` (default `20`) — *Gap: chưa phân trang server*.
- **Response Body (`200 OK`):** Spring `Page` với `content`:
  ```json
  {
    "content": [
      {
        "matchId": 15,
        "candidateId": 15,
        "candidateName": "Tran Thi B",
        "email": "user@example.com",
        "score": 78.4
      }
    ]
  }
  ```
- **Error Codes & Failure Handling:**
  - Nếu `jobPostingId` không tồn tại: trả `200 OK` với `content: []` (*Gap: không trả `404`*).
  - `401 Unauthorized`, `403 Forbidden`.
  - `503 Service Unavailable` (`"Dịch vụ AI đang bận; vui lòng thử lại sau"`) nếu FastAPI lỗi, timeout (120s), hoặc số lượng ứng viên > 100.

#### 11) `POST /api/match/{candidateId}/{jobPostingId}` (`Existing` – chưa gọi từ Frontend)
- **Purpose:** Tính và lưu điểm phù hợp cho đúng 1 cặp `(candidateId, jobPostingId)` vào bảng `match_scores`.
- **Headers:** `Authorization: Bearer <token>` (`CANDIDATE` chủ hồ sơ hoặc `HR` chủ job/cùng công ty).
- **Response Body (`200 OK`):** Entity `MatchScore` (`id`, `candidateId`, `jobPostingId`, `score`, `createdAt`).
- **Error Codes:** `400` (thiếu `cv_text`), `401`, `403`, `404`.

#### 12) `GET /api/match/job/{jobPostingId}` (`Existing` – chưa gọi từ Frontend)
- **Purpose:** Lấy danh sách bản ghi `match_scores` đã lưu trong DB cho 1 tin tuyển dụng.
- **Headers:** `Authorization: Bearer <token>` (role `HR` sở hữu job/cùng công ty).
- **Error Codes:** `401`, `403`, `404`.

---

### 2.4. Job Posting & Admin APIs (`JobPostingController`, `SeederController`)

| Method | Endpoint | Purpose | Auth / Role | Status & Error Codes | Ghi chú / Gap |
|---|---|---|---|---|---|
| `GET` | `/api/jobs` | Lấy toàn bộ tin tuyển dụng | Public (`Existing`) | `200 OK` | Không có phân trang |
| `GET` | `/api/jobs/{id}` | Lấy chi tiết 1 tin tuyển dụng | Public (`Existing`) | `200 OK`, `500` nếu không thấy (`orElseThrow()`) | *Gap:* Nên trả `404` |
| `POST` | `/api/jobs` | HR tạo tin tuyển dụng mới | `HR` (`Existing`) | `200 OK`, `401` | *Gap:* Thiếu `@Valid` phía server; `autoMatchForNewJobPosting` chưa triển khai |
| `PUT` | `/api/jobs/{id}` | HR sửa tin của mình/công ty mình | `HR` (`Existing`) | `200 OK`, `401`, `403`, `500` (not found) | Kiểm tra `canManageJob(hr, job)` |
| `DELETE` | `/api/jobs/{id}` | HR xóa tin của mình/công ty mình | `HR` (`Existing`) | `200 OK`, `401`, `403`, `500` (not found) | Kiểm tra `canManageJob(hr, job)` |
| `GET` | `/api/jobs/hr/my-company-jobs` | Lấy danh sách tin theo công ty HR | `HR` (`Existing`) | `200 OK`, `401` | Dùng `ContainingIgnoreCase` |
| `GET` | `/api/jobs/hr/{hrId}/my-jobs` | Lấy danh sách tin do chính HR đăng | `HR` (`hr.id == hrId`) | `200 OK`, `403` | Legacy API |
| `POST` | `/api/admin/seed-jobs` | Kích hoạt seed job từ nguồn ngoài | `ADMIN` (`Partially Implemented`) | `200 OK`, `403` | Chưa có UI & luồng tạo tài khoản `ADMIN` |

---

## 3. Danh mục API – FastAPI AI Service (`ai-service/main.py`)

| Method | Endpoint | Purpose | Request Body / Form | Response Body (`200 OK`) | Validation & Error Codes |
|---|---|---|---|---|---|
| `POST` | `/parse-cv` | Trích xuất text PDF (`pdfplumber`), phân loại SVM (+ rule fallback < 0.3), regex email/phone | `multipart/form-data`: `file` (PDF) | `{text, industry, industry_confidence, position, position_confidence, email, phone}` | `422`: không phải `.pdf`, file rỗng, PDF lỗi, hoặc không trích xuất được text |
| `POST` | `/classify/industry` | Phân loại ngành nghề từ text CV | JSON `{"cv_text": "..."}` | `{"predicted_label": "...", "confidence": 0.85}` | `422` nếu thiếu `cv_text` |
| `POST` | `/classify/position` | Phân loại vị trí từ text CV | JSON `{"cv_text": "..."}` | `{"predicted_label": "...", "confidence": 0.72}` | `422` nếu thiếu `cv_text` |
| `POST` | `/match-score` | Chấm điểm 1 CV với 1 JD (55% TF-IDF + 45% Keyword) | JSON `{"cv_text"|"cvText": "...", "job_description"|"jobDescription": "..."}` | `{"match_score": 0.725, "match_percent": 72.5}` | Nếu 1 trong 2 chuỗi rỗng trả `0.0` (`200 OK`); lỗi nội bộ fallback `0.0` |
| `POST` | `/match-scores` | Chấm điểm batch 1 JD với tối đa 100 CV | JSON `{"job_description": "...", "candidates": [{"candidate_id": 1, "cv_text": "..."}]}` | `{"scores": [{"candidate_id": 1, "match_percent": 72.5}]}` | `422` nếu `len(candidates) > 100` |
| `POST` | `/match-topcv` | Crawl TopCV theo `keyword` (timeout 5s) + chấm điểm; fallback 3 job `DEMO` | JSON `{"keyword": "Backend Developer", "cv_text": "...", "candidate_id": "15"}` | `{"status": "success", "keyword_searched": "...", "content": [{"jobTitle", "companyName", "url", "score", "source": "TOPCV"|"DEMO"}]}` | Luôn trả `200 OK` nhờ cơ chế fallback `DEMO` |
