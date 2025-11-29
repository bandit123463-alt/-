DROP DATABASE IF EXISTS joblink_db;

CREATE DATABASE joblink_db;
USE joblink_db;

-- 1) Users (공통)
CREATE TABLE users (
  user_id INT AUTO_INCREMENT PRIMARY KEY,
  user_name VARCHAR(150) UNIQUE NOT NULL,
  user_password VARCHAR(255) NOT NULL,
  user_role ENUM('job_seeker','recruiter') NOT NULL,
  signedin_date DATETIME DEFAULT CURRENT_TIMESTAMP,
  phone VARCHAR(20) NOT NULL DEFAULT '01000000000'
);

-- 2) Occupations master
CREATE TABLE occupations (
  occupation_id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(150) UNIQUE NOT NULL
);

-- 3) Institutions
CREATE TABLE edu_institutions (
  institution_id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  nation VARCHAR(100)
);

-- 4) Certifications master
CREATE TABLE certifications (
  cert_id INT AUTO_INCREMENT PRIMARY KEY,
  cert_name VARCHAR(255) NOT NULL,
  issuing_org VARCHAR(255)
);

-- 5) Job seeker profile
CREATE TABLE job_seekers (
  js_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT UNIQUE NOT NULL,
  jobseek_name VARCHAR(200),
  birth DATE,
  introduction TEXT,  -- <===== 새로 추가됨
  CONSTRAINT fk_jobseek_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 6) Recruiter profile
CREATE TABLE recruiters (
  r_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT UNIQUE NOT NULL,
  company_name VARCHAR(200),
  CONSTRAINT fk_recruiter_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 7) Career history
CREATE TABLE career_history (
  career_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  occupation_id INT NOT NULL,
  duration INT,
  CONSTRAINT fk_career_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
  CONSTRAINT fk_career_occupation FOREIGN KEY (occupation_id) REFERENCES occupations(occupation_id)
);

-- 8) Education records
CREATE TABLE educations (
  education_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  institution_id INT NOT NULL,
  degree enum("학사","석사","박사"),
  gpa DECIMAL(3,2),
  major VARCHAR(150),
  CONSTRAINT fk_edu_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
  CONSTRAINT fk_edu_institution FOREIGN KEY (institution_id) REFERENCES edu_institutions(institution_id)
);

-- 9) User's acquired certifications
CREATE TABLE user_certifications (
  uc_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  cert_id INT NOT NULL,
  acquired_date DATE,
  UNIQUE KEY uq_user_cert (user_id, cert_id),
  CONSTRAINT fk_user_cert_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
  CONSTRAINT fk_user_cert_cert FOREIGN KEY (cert_id) REFERENCES certifications(cert_id)
);

-- 10) Job posts
CREATE TABLE job_posts (
  post_id INT AUTO_INCREMENT PRIMARY KEY,
  recruiter_user_id INT NOT NULL,
  title VARCHAR(255),
  deadline DATE,
  pay_per_month DECIMAL(10,2),
  description VARCHAR(200),
  posted_date DATETIME DEFAULT CURRENT_TIMESTAMP,
  location VARCHAR(255), -- <===== 새로 추가됨
  CONSTRAINT fk_jobpost_recruiter FOREIGN KEY (recruiter_user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 11) Required certs for a post
CREATE TABLE post_required_certifications (
  prc_id INT AUTO_INCREMENT PRIMARY KEY,
  post_id INT NOT NULL,
  cert_id INT NOT NULL,
  UNIQUE KEY uq_post_cert (post_id, cert_id),
  CONSTRAINT fk_post_cert_post FOREIGN KEY (post_id) REFERENCES job_posts(post_id) ON DELETE CASCADE,
  CONSTRAINT fk_post_cert_cert FOREIGN KEY (cert_id) REFERENCES certifications(cert_id)
);

-- 12) Required occupations for a post
CREATE TABLE post_required_occupations (
  pro_id INT AUTO_INCREMENT PRIMARY KEY,
  post_id INT NOT NULL,
  occupation_id INT NOT NULL,
  min_duration INT,
  UNIQUE KEY uq_post_occ (post_id, occupation_id),
  CONSTRAINT fk_post_occ_post FOREIGN KEY (post_id) REFERENCES job_posts(post_id) ON DELETE CASCADE,
  CONSTRAINT fk_post_occ_occupation FOREIGN KEY (occupation_id) REFERENCES occupations(occupation_id)
);

-- 13) Applications
CREATE TABLE applications (
  app_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  post_id INT NOT NULL,
  applied_date DATETIME DEFAULT CURRENT_TIMESTAMP,
  status VARCHAR(50),
  UNIQUE KEY uq_user_post (user_id, post_id),
  CONSTRAINT fk_app_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
  CONSTRAINT fk_app_post FOREIGN KEY (post_id) REFERENCES job_posts(post_id) ON DELETE CASCADE
);

-- 14) Announcements
CREATE TABLE announcements (
  announcement_id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(255) NOT NULL,
  content TEXT NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);


-- 샘플 -------------------------------------------------------------------------------------







/* ============================================================
   마스터 테이블: Occupations
============================================================ */
INSERT INTO occupations (name) VALUES
('백엔드 개발자'),
('프론트엔드 개발자'),
('데이터 엔지니어'),
('AI 연구원'),
('DevOps 엔지니어'),
('게임 개발자');


/* ============================================================
   마스터 테이블: Certifications
============================================================ */
INSERT INTO certifications (cert_name, issuing_org) VALUES
('정보처리기사', '한국산업인력공단'),
('SQLD', '한국데이터산업진흥원'),
('ADsP', '한국데이터산업진흥원'),
('리눅스마스터 2급', '한국정보통신진흥협회'),
('네트워크관리사 2급', '한국정보통신자격협회');


/* ============================================================
   마스터 테이블: Education Institutions (중졸~박사)
============================================================ */
INSERT INTO edu_institutions (name, nation) VALUES
('한국공학대', 'Korea'),
('고려대', 'Korea'),
('서울대', 'Korea'),
('연세대', 'Korea'),
('카이스트', 'Korea'),
('지스트', 'Korea');


/* ===========================================
   USERS (job_seeker 10명 + recruiter 5명)
   =========================================== */
INSERT INTO users (user_name, user_password, user_role, phone) VALUES
('hong', 'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'job_seeker', '010-0000-1001'),
('kim',  'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'job_seeker', '010-0000-1002'),
('lee',  'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'job_seeker', '010-0000-1003'),
('park', 'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'job_seeker', '010-0000-1004'),
('choi', 'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'job_seeker', '010-0000-1005'),
('jang', 'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'job_seeker', '010-0000-1006'),
('oh',   'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'job_seeker', '010-0000-1007'),
('seo',  'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'job_seeker', '010-0000-1008'),
('kang', 'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'job_seeker', '010-0000-1009'),
('yoo',  'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'job_seeker', '010-0000-1010'),

('rec1', 'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'recruiter', '010-0000-2001'),
('rec2', 'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'recruiter', '010-0000-2002'),
('rec3', 'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'recruiter', '010-0000-2003'),
('rec4', 'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'recruiter', '010-0000-2004'),
('rec5', 'scrypt:32768:8:1$DRdk2vbGWNKnH0Hz$bb5cb29e916f795cfd28638c4d682c2066cc0cf585a6391cff4921697d62df558bc435108b0bad3f7859ba33257e9563a97e758d49580e04eb8d00788fc7cffa', 'recruiter', '010-0000-2005');

INSERT INTO job_seekers (user_id, jobseek_name, birth, introduction) VALUES
(1, '홍길동', '1980-05-20', '안녕하세요 홍길동입니다.'),
(2, '김영희', '1978-11-03', '포트폴리오 열공 중'),
(3, '이철수', '1999-02-11', '풀스택 개발자 준비'),
(4, '박민수', '1987-08-14', '백엔드 지망'),
(5, '최지은', '2001-01-21', '프론트엔드 지망'),
(6, '장서윤', '1996-07-10', 'AI 연구원 준비'),
(7, '오세훈', '1979-03-28', 'DevOps 관심'),
(8, '김다엔', '1985-12-07', '데이터 엔지니어 준비'),
(9, '강준호', '1978-04-30', '게임 개발자 지망'),
(10, '유미나', '2002-09-19', '모바일 개발자 준비');

INSERT INTO recruiters (user_id, company_name) VALUES
(11, '네오소프트'),
(12, '블루텍'),
(13, '아이티윙'),
(14, '한빛전자'),
(15, '스마트웨이브');



/* ============================================================
   JOB SEEKER EDUCATIONS
============================================================ */
INSERT INTO educations (user_id, institution_id, degree, gpa, major) VALUES
(1, 4,'학사' ,3.80, '컴퓨터공학'),
(2, 4,'학사' ,3.40, '정보보안'),
(3, 4,'학사' ,3.60, '소프트웨어'),
(4, 5,'박사' ,4.00, 'AI'),
(5, 4,'석사' ,3.20, '프론트엔드'),
(6, 6,'박사' ,4.00, '데이터사이언스');



/* ============================================================
   JOB SEEKER CERTIFICATIONS
============================================================ */
INSERT INTO user_certifications (user_id, cert_id, acquired_date) VALUES
(1, 1, '2023-06-01'),
(1, 2, '2024-03-01'),
(2, 3, '2024-04-10'),
(3, 1, '2023-09-18'),
(4, 4, '2022-12-20'),
(5, 1, '2024-02-11'),
(6, 5, '2023-07-07');



/* ============================================================
   JOB SEEKER CAREER HISTORY
============================================================ */
INSERT INTO career_history (user_id, occupation_id, duration) VALUES
(1, 1, 12),
(2, 2, 6),
(3, 1, 1),
(4, 3, 8),
(5, 2, 2),
(6, 4, 1);



/* ============================================================
   JOB POSTS (각 recruiter 1개)
============================================================ */
INSERT INTO job_posts (recruiter_user_id, title, deadline, pay_per_month, description, location) VALUES
(11, '백엔드 주니어 개발자 모집', '2025-12-31', 350, 'Spring 기반 웹 서버 개발', '서울'),
(12, '프론트엔드 React 개발자 모집', '2025-11-30', 330, 'React/TS 기반 웹 개발', '부산'),
(13, '데이터 엔지니어 신입', '2025-10-15', 370, 'ETL 및 데이터 파이프라인 구축', '서울'),
(14, 'AI 연구원 인턴', '2025-09-01', 300, '머신러닝/딥러닝 연구', '대전'),
(15, 'Unity 게임 개발자', '2025-12-01', 360, 'Unity 엔진 기반 게임 개발', '서울');



/* ============================================================
   POST REQUIRED OCCUPATIONS
============================================================ */
INSERT INTO post_required_occupations (post_id, occupation_id, min_duration) VALUES
(1, 1, 12),
(2, 2, 12),
(3, 3, 12),
(4, 4, 12),
(5, 6, 12);



/* ============================================================
   POST REQUIRED CERTIFICATIONS
============================================================ */
INSERT INTO post_required_certifications (post_id, cert_id) VALUES
(1, 1),
(2, 3),
(3, 2),
(4, 4),
(5, 1);



/* ============================================================
   APPLICATIONS (지원)
============================================================ */
INSERT INTO applications (user_id, post_id, status) VALUES
(1, 1, 'pending'),
(2, 1, 'pending'),
(3, 2, 'pending'),
(4, 3, 'pending'),
(5, 4, 'pending'),
(6, 5, 'pending'),
(7, 3, 'pending'),
(8, 2, 'pending'),
(9, 1, 'pending'),
(10,5, 'pending');


