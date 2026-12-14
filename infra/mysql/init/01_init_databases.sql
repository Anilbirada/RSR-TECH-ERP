-- Initialize RSR TECH ERP MySQL 8.4 LTS Databases
CREATE DATABASE IF NOT EXISTS rsr_platform_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

CREATE DATABASE IF NOT EXISTS rsr_erp_shared
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

CREATE DATABASE IF NOT EXISTS rsr_erp_test
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

CREATE DATABASE IF NOT EXISTS rsr_platform_test
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;

GRANT ALL PRIVILEGES ON rsr_platform_db.* TO 'rsr_erp_app'@'%';
GRANT ALL PRIVILEGES ON rsr_erp_shared.* TO 'rsr_erp_app'@'%';
GRANT ALL PRIVILEGES ON rsr_erp_test.* TO 'rsr_erp_app'@'%';
GRANT ALL PRIVILEGES ON rsr_platform_test.* TO 'rsr_erp_app'@'%';
FLUSH PRIVILEGES;
