
USE ckd_prediction;

CREATE TABLE patients (
    patient_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    age INT,
    address TEXT,
    phone_number VARCHAR(15),
    guardian_name VARCHAR(100),
    guardian_number VARCHAR(15),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
DESCRIBE patients;