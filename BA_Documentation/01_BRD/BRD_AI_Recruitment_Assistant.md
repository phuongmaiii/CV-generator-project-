# BUSINESS REQUIREMENTS DOCUMENT (BRD)
**Dự án:** AI Recruitment Assistant – Candidate Screening & Recommendation System  
**Phiên bản:** 1.0 (Đối chiếu trực tiếp từ source code thực tế)  
**Ngày lập:** 2026-12-15  
**Author:** [My Name] – Personal Portfolio Project  

> **Quy ước gắn nhãn trạng thái trong toàn bộ bộ tài liệu:**  
> - `Existing`: Đã tồn tại và vận hành trong source code thực tế.  
> - `Partially Implemented`: Đã triển khai một phần (ví dụ: có ở Backend/Research nhưng chưa tích hợp Frontend hoặc còn giới hạn).  
> - `Proposed`: Đề xuất bổ sung cho giai đoạn tiếp theo, chưa triển khai.  
> - `Not Verified`: Chưa đủ bằng chứng xác nhận trên môi trường chạy thực tế (production/DB).

---

## 1. Project Overview

**AI Recruitment Assistant** là nền tảng hỗ trợ tuyển dụng tự động hóa một phần quy trình xử lý hồ sơ (CV PDF), phân loại ngành nghề/vị trí và tính điểm phù hợp giữa CV ứng viên với mô tả công việc (Job Description – JD) cho thị trường IT Việt Nam (`Existing`).

**Kiến trúc triển khai thực tế (đã xác minh từ source code):**
- **Frontend:** React 19 + Vite + Ant Design 6 + Axios (`frontend/`), triển khai trên Vercel.
- **Backend:** Spring Boot 4.1.1-SNAPSHOT (Java 17) + Spring Data JPA + HikariCP (`backend-service/`), triển khai trên Render.
- **AI Service:** FastAPI + `pdfplumber` + `scikit-learn` (SVM + TF-IDF cosine similarity) + Regex/Rule-based fallback + BeautifulSoup4 crawl TopCV (`ai-service/`), triển khai trên Render.
- **Database:** PostgreSQL (Supabase trên production; PostgreSQL 15 trên Docker Compose local).

---

## 2. Business Problem

1. **Tốn thời gian sàng lọc CV thủ công:** HR phải đọc hàng chục đến hàng trăm CV PDF với bố cục không đồng nhất để đối chiếu kỹ năng và vị trí tuyển dụng, dễ gây quá tải và bỏ sót ứng viên phù hợp.
2. **Thiếu công cụ xếp hạng định lượng:** Việc đánh giá mức độ phù hợp giữa CV và JD thường mang tính cảm tính, không có điểm số chuẩn hóa để ưu tiên ứng viên tiềm năng.
3. **Ứng viên khó tự đánh giá mức độ phù hợp:** Ứng viên nộp CV không biết hồ sơ của mình được hệ thống phân loại vào vị trí nào hoặc phù hợp bao nhiêu % với các cơ hội việc làm hiện có trên thị trường.
4. **Rủi ro giả mạo tài khoản HR:** Nếu không kiểm soát xác thực doanh nghiệp khi đăng ký HR, người dùng không thuộc công ty có thể đăng tin giả mạo hoặc xem dữ liệu ứng viên.

---

## 3. Business Objectives

| Mã mục tiêu | Mục tiêu nghiệp vụ | Trạng thái hiện tại |
|---|---|---|
| **BO-01** | Tự động hóa trích xuất văn bản từ CV PDF và phân loại ngành nghề/vị trí ứng viên bằng mô hình lai (SVM + Rule-based fallback). | `Existing` |
| **BO-02** | Cung cấp cơ chế tính điểm phù hợp định lượng (0–100%) giữa CV và JD (kết hợp 55% TF-IDF cosine similarity + 45% Keyword overlap) cho cả chiều Ứng viên → Việc làm và HR → Ứng viên. | `Existing` |
| **BO-03** | Hỗ trợ quản lý tin tuyển dụng theo công ty và kiểm soát đăng ký HR theo domain email doanh nghiệp (với danh sách công ty xác thực). | `Existing` |
| **BO-04** | Chuẩn hóa việc trích xuất các trường có cấu trúc (tên, kỹ năng, học vấn, kinh nghiệm) và cho phép HR rà soát/chỉnh sửa dữ liệu trích xuất để nâng cao chất lượng dữ liệu. | `Proposed` (NER mới ở mức `Partially Implemented` trong `ai-service/research/`) |

---

## 4. Project Scope

### 4.1. In Scope (Phạm vi dự án)

- **Quản lý tài khoản & Phân quyền cơ bản (`Existing`):** Đăng ký/đăng nhập cho 2 vai trò `CANDIDATE` và `HR`, mã hóa mật khẩu bằng BCrypt, cấp UUID token có thời hạn 24 giờ, kiểm tra email domain cho 4 công ty xác thực (`FPT Software`, `Viettel Group`, `VNG Corporation`, `Shopee Vietnam`).
- **Xử lý & Phân loại CV PDF (`Existing`):** Ứng viên tải lên CV định dạng `.pdf`; FastAPI trích xuất raw text bằng `pdfplumber`, phân loại `industry` & `position` (SVM, fallback rule-based khi confidence < 0.3), trích xuất `email` & `phone` bằng regex (lưu ý: Backend hiện chỉ lưu `cvText`, `industry`, `position`, chưa lưu `phone` và `skills`).
- **Gợi ý việc làm cho Ứng viên (`Existing`):** Tự động tìm kiếm và tính điểm phù hợp với tin tuyển dụng từ TopCV (có fallback `DEMO` khi crawl thất bại), lưu vào `application_matches`, hiển thị trên Candidate Dashboard và cho phép làm mới (`Refresh`).
- **Quản lý tin tuyển dụng & Xếp hạng ứng viên cho HR (`Existing`):** HR tạo/sửa/xóa tin tuyển dụng của công ty, xem danh sách ứng viên xếp hạng theo điểm AI (`GET /api/match/job/{id}/ranked`), và xem chi tiết hồ sơ ứng viên (read-only).
- **So khớp nhanh CV – JD cho HR (`Partially Implemented`):** Có API `POST /api/candidates/match-jd` ở Backend nhưng chưa có màn hình Frontend.
- **Seed dữ liệu việc làm bởi Admin (`Partially Implemented`):** Có API `POST /api/admin/seed-jobs` kiểm tra role `ADMIN`, nhưng chưa có luồng tạo tài khoản `ADMIN` hoặc UI quản trị.

### 4.2. Out of Scope (Ngoài phạm vi hệ thống hiện tại)

- Đọc định dạng CV khác ngoài PDF (`.docx`, `.png`, ảnh scan OCR).
- Tích hợp mô hình Deep Learning / LLM / Embedding nặng (BERT, SentenceTransformers) vào production (giới hạn RAM ~512MB trên Render free tier).
- Chỉnh sửa thông tin trích xuất CV bởi HR (`PUT /api/candidates/{id}`), lưu lịch sử chỉnh sửa (Audit Log) và quy trình phỏng vấn/offer/gửi email tự động.
- Quản lý tài khoản Admin trên giao diện, JWT chuẩn kèm Refresh Token, và Spring Security Filter tập trung.
- Thanh toán, tích hợp ATS bên thứ ba (Workday, Greenhouse) hoặc đa ngôn ngữ ngoài Việt/Anh.

---

## 5. Stakeholders

| Stakeholder | Vai trò & Trách nhiệm | Trạng thái trong hệ thống |
|---|---|---|
| **Candidate (Ứng viên)** | Đăng ký/đăng nhập, upload một hoặc nhiều CV PDF (mỗi lần upload là 1 hồ sơ ứng tuyển), xem danh sách vị trí đã ứng tuyển, xem danh sách việc làm gợi ý và % phù hợp, chủ động làm mới danh sách gợi ý. | `Existing` |
| **HR / Recruiter (Nhà tuyển dụng)** | Đăng ký tài khoản theo công ty (xác thực domain với nhóm công ty được cấu hình), tạo/sửa/xóa tin tuyển dụng, xem danh sách ứng viên được xếp hạng theo AI Score cho từng tin tuyển dụng, xem chi tiết nội dung CV (read-only). | `Existing` |
| **System Administrator (Quản trị viên)** | Kích hoạt seed dữ liệu tin tuyển dụng qua `POST /api/admin/seed-jobs` (yêu cầu role `ADMIN` trong DB). Hiện chưa có giao diện quản trị và chưa có API đăng ký role `ADMIN`. | `Partially Implemented` |
| **Engineering / AI Team** | Vận hành 3 dịch vụ (React, Spring Boot, FastAPI), duy trì mô hình SVM/TF-IDF, cập nhật bộ crawl TopCV và thực hiện migration DB thủ công. | `Existing` |

---

## 6. Business Requirements

| Mã BR | Mô tả yêu cầu nghiệp vụ | Trạng thái |
|---|---|---|
| **BR-01** | Hệ thống phải tách biệt luồng nghiệp vụ và quyền truy cập giữa `CANDIDATE` và `HR`, bảo vệ phiên đăng nhập bằng token có thời hạn (24h). | `Existing` |
| **BR-02** | Hệ thống phải ngăn chặn đăng ký HR giả mạo đối với các doanh nghiệp nằm trong danh sách xác thực domain email. | `Existing` |
| **BR-03** | Một ứng viên phải có thể nộp nhiều CV cho nhiều vị trí khác nhau mà không ghi đè dữ liệu hoặc kết quả matching của hồ sơ trước đó. | `Existing` |
| **BR-04** | Khi nhận CV PDF hợp lệ, hệ thống phải trích xuất được văn bản và tự động phân loại ngành nghề/vị trí với cơ chế fallback khi độ tin cậy mô hình thấp (< 0.3). | `Existing` |
| **BR-05** | Hệ thống phải lưu trữ kết quả matching cho ứng viên để đảm bảo tính nhất quán khi xem lại, đồng thời gắn nhãn minh bạch giữa dữ liệu thật (`TOPCV`) và dữ liệu giả lập (`DEMO`). | `Existing` |
| **BR-06** | HR phải xem được danh sách ứng viên xếp hạng giảm dần theo điểm AI cho từng tin tuyển dụng thuộc công ty mình và xem được nội dung CV chi tiết của ứng viên đó. | `Existing` |
| **BR-07** | Hệ thống cần mở rộng khả năng trích xuất trường có cấu trúc (skills, experience, education) và cho phép HR hiệu chỉnh dữ liệu trích xuất kèm ghi nhận lịch sử để cải thiện mô hình. | `Proposed` |

---

## 7. Success Metrics / KPIs

> **Lưu ý:** Hiện chưa có dữ liệu đo lường vận hành thực tế trên môi trường production (`Not Verified`). Bảng dưới đây định nghĩa bộ KPI chuẩn, công thức tính và phương thức thu thập dữ liệu để theo dõi khi vận hành.
>
> **Update 2026-12-15 (local test DB, 180 synthetic CVs – not production):** KPI-01 parse success 180/180 (100%); KPI-03 production overall field-level accuracy 16.67% (email 100%, phone 0%); KPI-04 not calculable (no HR correction data); KPI-05 coverage 100%; KPI-06 real TopCV share 0% (TopCV returned HTTP 429). Details: [SQL_Results.md](../08_SQL_Data_Analysis/SQL_Results.md).
> (Riêng bộ thử nghiệm offline trên 180 CV tổng hợp trong `data/nlp_extraction_output/evaluation_report.json` chỉ thuộc nhánh nghiên cứu NER, chưa chạy trên production.)

| Mã KPI | Tên chỉ số | Định nghĩa | Công thức tính | Cách thu thập dữ liệu | Trạng thái đo lường |
|---|---|---|---|---|---|
| **KPI-01** | **CV Parsing Success Rate** | Tỷ lệ file CV PDF hợp lệ được trích xuất văn bản thành công qua `/parse-cv`. | $\frac{\text{Số request } /parse\text{-}cv \text{ trả về HTTP 200}}{\text{Tổng số request } /parse\text{-}cv \text{ có file PDF hợp lệ}} \times 100\%$ | Log Spring Boot (`logs/cv-recruitment.log`) & FastAPI access logs. | `Not Verified` (chưa có log production đầy đủ) |
| **KPI-02** | **Classification Confidence Rate (SVM Coverage)** | Tỷ lệ CV được mô hình SVM phân loại trực tiếp (confidence ≥ 0.3) mà không phải fallback sang rule-based. | $\frac{\text{Số CV có } confidence \ge 0.3}{\text{Tổng số CV đã parse thành công}} \times 100\%$ | Ghi log trường `position_confidence` và `industry_confidence` từ `/parse-cv` vào DB (`Proposed` thêm cột log). | `Proposed` |
| **KPI-03** | **CV Extraction Field Accuracy** | Độ chính xác trích xuất từng trường (`email`, `phone`, `skills`, `position`, v.v.) so với dữ liệu chuẩn (ground-truth). | $\text{F1} = \frac{2 \times \text{Precision} \times \text{Recall}}{\text{Precision} + \text{Recall}}$ hoặc $\frac{\text{Số trường khớp}}{\text{Tổng số trường đánh giá}} \times 100\%$ | Truy vấn SQL so sánh bảng kết quả trích xuất với bộ ground-truth JSON (chi tiết tại Task 8). | `Partially Implemented` (mới có offline research benchmark) |
| **KPI-04** | **HR Correction Rate** | Tỷ lệ trường thông tin do AI trích xuất bị HR chỉnh sửa lại trong quá trình rà soát. | $\frac{\text{Số trường bị HR sửa}}{\text{Tổng số trường AI trích xuất được HR rà soát}} \times 100\%$ | Ghi nhận qua bảng audit `candidate_field_corrections` (proposed; prototype: `eval.hr_field_correction`, currently empty) (`Proposed` ở Task 8). | `Proposed` |
| **KPI-05** | **Candidate Matching Coverage** | Tỷ lệ hồ sơ ứng viên có ít nhất 1 kết quả matching hợp lệ (`TOPCV` hoặc `match_scores`). | $\frac{\text{Số candidate có ít nhất 1 bản ghi match}}{\text{Tổng số candidate có } cv\_text \text{ hợp lệ}} \times 100\%$ | Truy vấn SQL trực tiếp trên bảng `candidates`, `application_matches`, `match_scores` (chi tiết tại Task 8). | `Existing` (truy vấn chạy được trên schema hiện tại) |
| **KPI-06** | **Real Job Crawl Rate (TopCV Reliability)** | Tỷ lệ kết quả gợi ý việc làm cho ứng viên đến từ dữ liệu thật (`source = 'TOPCV'`) thay vì fallback `DEMO`. | $\frac{\text{Số bản ghi } application\_matches \text{ có } source = \text{'TOPCV'}}{\text{Tổng số bản ghi } application\_matches} \times 100\%$ | Truy vấn SQL trên cột `application_matches.source`. | `Existing` |

---

## 8. Assumptions and Constraints

### 8.1. Assumptions (Giả định)
- CV ứng viên tải lên là file PDF chứa lớp văn bản (text-based PDF), không phải ảnh scan; ngôn ngữ chủ yếu là tiếng Việt hoặc tiếng Anh trong lĩnh vực CNTT.
- Cơ sở dữ liệu PostgreSQL/Supabase đã được chạy script `migration_dashboard.sql` thủ công để bỏ ràng buộc `UNIQUE` trên `candidates.email`, bổ sung `account_id`, `token_issued_at` và bảng `application_matches`.
- Người dùng HR thuộc 4 doanh nghiệp có trong cấu hình xác thực sở hữu email công ty hợp lệ.

### 8.2. Constraints (Ràng buộc kỹ thuật & vận hành)
- **Tài nguyên hạ tầng:** Backend và AI Service triển khai trên Render free tier (giới hạn ~512MB RAM, có cold-start), do đó bắt buộc dùng mô hình nhẹ (SVM + TF-IDF) thay vì Deep Learning/LLM và đặt `ReadTimeout = 120s` ở `RestTemplateConfig`.
- **Giới hạn batch matching:** Endpoint `POST /match-scores` giới hạn tối đa **100 CV mỗi request** (`HTTP 422` nếu vượt quá), trong khi `MatchScoreController.getRankedCandidatesForJob` đang tải toàn bộ `candidateRepository.findAll()` — đây là điểm nghẽn khi dữ liệu vượt 100 hồ sơ.
- **Phụ thuộc bên thứ ba:** Tính năng gợi ý việc làm phụ thuộc vào cấu trúc HTML của `topcv.vn` (không có API chính thức), dễ gãy khi TopCV thay đổi DOM hoặc chặn IP.
- **Bảo mật & Kiểm thử:** Hệ thống dùng UUID token lưu DB (không dùng JWT/Spring Security filter) và chưa có bộ automated tests hoàn chỉnh (`CvRecruitmentServiceApplicationTests` mới có test `contextLoads` rỗng).

---

*Tài liệu này được đối chiếu trực tiếp với source code tại `frontend/`, `backend-service/`, `ai-service/` và `data/`.*
