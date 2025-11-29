USE joblink_db;

SET FOREIGN_KEY_CHECKS = 0;

TRUNCATE TABLE applications;
TRUNCATE TABLE post_required_occupations;
TRUNCATE TABLE post_required_certifications;
TRUNCATE TABLE job_posts;
TRUNCATE TABLE user_certifications;
TRUNCATE TABLE educations;
TRUNCATE TABLE career_history;
TRUNCATE TABLE recruiters;
TRUNCATE TABLE job_seekers;
TRUNCATE TABLE certifications;
TRUNCATE TABLE edu_institutions;
TRUNCATE TABLE occupations;
TRUNCATE TABLE announcements;
TRUNCATE TABLE users;

SET FOREIGN_KEY_CHECKS = 1;
