-- Database initialization for Water Monitoring
CREATE DATABASE IF NOT EXISTS water_monitoring DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE water_monitoring;

CREATE TABLE IF NOT EXISTS water_levels (
  id INT AUTO_INCREMENT PRIMARY KEY,
  sensor_value INT NOT NULL,
  water_level VARCHAR(32) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_created_at (created_at)
);

-- Optional: limit table size by deleting old rows (example)
-- DELETE FROM water_levels WHERE created_at < NOW() - INTERVAL 30 DAY;