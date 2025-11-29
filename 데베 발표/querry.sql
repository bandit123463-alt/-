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

