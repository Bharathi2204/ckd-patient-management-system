-- DROP TABLE prediction_records;
USE ckd_prediction;

CREATE TABLE prediction_records (
    record_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,

    age INT,
    bp DECIMAL(6,2),
    sg DECIMAL(4,3),
    al INT,
    su INT,
    bgr DECIMAL(8,2),
    bu DECIMAL(8,2),
    sc DECIMAL(8,2),
    sod DECIMAL(8,2),
    pot DECIMAL(8,2),
    hemo DECIMAL(5,2),
    pcv DECIMAL(6,2),
    wbcc DECIMAL(10,2),
    rbcc DECIMAL(6,2),

    rbc VARCHAR(20),
    pc VARCHAR(20),
    pcc VARCHAR(20),
    ba VARCHAR(20),
    htn VARCHAR(20),
    dm VARCHAR(20),
    cad VARCHAR(20),
    appet VARCHAR(20),
    pe VARCHAR(20),
    ane VARCHAR(20),

    prediction VARCHAR(20) NOT NULL,
    confidence DECIMAL(5,2),
    actual_result ENUM('CKD', 'Not CKD') DEFAULT NULL,

    visit_datetime DATETIME DEFAULT CURRENT_TIMESTAMP,
    verified_by INT,
    verified_at DATETIME,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (patient_id)
        REFERENCES patients(patient_id),

    FOREIGN KEY (verified_by)
        REFERENCES admins(admin_id)
        ON DELETE RESTRICT
);
DESCRIBE prediction_records;