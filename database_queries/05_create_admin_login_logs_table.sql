
USE ckd_prediction;

CREATE TABLE admin_login_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    admin_id INT,
    login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    login_status VARCHAR(20) NOT NULL,
    FOREIGN KEY (admin_id)
        REFERENCES admins(admin_id)
        ON DELETE RESTRICT
);

DESCRIBE admin_login_logs;