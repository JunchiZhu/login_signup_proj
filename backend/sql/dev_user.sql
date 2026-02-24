-- Optional dev helper: create app_user used by backend/.env.example
-- Run as a privileged MySQL user (e.g., root).

CREATE USER IF NOT EXISTS 'app_user'@'localhost' IDENTIFIED BY 'app_password';
CREATE USER IF NOT EXISTS 'app_user'@'%' IDENTIFIED BY 'app_password';

GRANT ALL PRIVILEGES ON login_demo.* TO 'app_user'@'localhost';
GRANT ALL PRIVILEGES ON login_demo.* TO 'app_user'@'%';

FLUSH PRIVILEGES;

