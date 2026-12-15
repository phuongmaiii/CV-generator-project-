"""Reproduces BUG-03 end-to-end: HR ranking when the DB holds > 100 candidates with cv_text."""
import requests, uuid, time, json, os, datetime
BE = 'http://localhost:8080'
em = f'hr.bug03.{uuid.uuid4().hex[:5]}@fpt.com.vn'; pw = 'P' + uuid.uuid4().hex[:9]
requests.post(BE + '/api/auth/register', json={'email': em, 'password': pw, 'fullName': 'HR Bug03', 'role': 'HR',
                                               'companyName': 'FPT Software'}).raise_for_status()
t = requests.post(BE + '/api/auth/login', json={'email': em, 'password': pw}).json()['token']
h = {'Authorization': 'Bearer ' + t}
j = requests.post(BE + '/api/jobs', headers=h, json={'title': 'Java Backend Developer',
    'description': 'Build REST APIs with Java Spring Boot', 'requirements': 'Java, Spring Boot, PostgreSQL, Docker',
    'location': 'HCM', 'deadline': '2027-01-31'}).json()
t0 = time.time()
r = requests.get(f"{BE}/api/match/job/{j['id']}/ranked", headers=h, timeout=300)
out = {"test": "BUG-03 reproduction (TC-BND-04)", "executed_at": datetime.datetime.now().isoformat(timespec='seconds'),
       "job_id": j['id'], "http_status": r.status_code, "duration_s": round(time.time() - t0, 1), "body": r.text[:300]}
print(json.dumps(out, ensure_ascii=False, indent=2))
json.dump(out, open(os.path.join(os.path.dirname(__file__), 'bug03_reproduction.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
