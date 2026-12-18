# Database Design (MySQL, via Flask-SQLAlchemy models in `app/models.py`)

Tables are created automatically by `python -m scripts.init_db`.

## ER diagram (Mermaid – paste into https://mermaid.live to export an image)
```mermaid
erDiagram
    USERS ||--o| STUDENTS : "is"
    USERS ||--o| TEACHERS : "is"
    TEACHERS ||--o{ SUBJECTS : teaches
    TEACHERS ||--o{ CLASSES : "class teacher of"
    CLASSES ||--o{ STUDENTS : contains
    STUDENTS ||--o{ STUDENT_ACADEMIC_RECORDS : has
    SUBJECTS ||--o{ STUDENT_ACADEMIC_RECORDS : "recorded for"
    STUDENTS ||--o{ PREDICTIONS : has
    PREDICTIONS ||--o{ RECOMMENDATIONS : generates
    USERS ||--o{ PREDICTIONS : "predicted_by"
    USERS ||--o{ UPLOADED_DATASETS : uploads
    USERS ||--o{ ACTIVITY_LOGS : performs
```

## Tables
**users** – PK `id` · `username` VARCHAR(50) UNIQUE NOT NULL · `email` VARCHAR(120) UNIQUE NOT NULL · `password_hash` VARCHAR(255) NOT NULL · `role` VARCHAR(10) NOT NULL CHECK in (admin, teacher, student) · `full_name` VARCHAR(100) · `is_approved` BOOLEAN (teachers need approval) · `created_at` DATETIME.

**teachers** – PK `id` · FK `user_id`→users.id (UNIQUE, ON DELETE CASCADE) · `employee_code` VARCHAR(30) UNIQUE · `department` VARCHAR(80) · `phone` VARCHAR(20).

**classes** – PK `id` · `name` VARCHAR(60) · `division` VARCHAR(10) · `department` VARCHAR(80) · `semester` INT · FK `teacher_id`→teachers.id (SET NULL) · UNIQUE(name, division).

**subjects** – PK `id` · `code` VARCHAR(20) UNIQUE · `name` VARCHAR(100) · `semester` INT · FK `teacher_id`→teachers.id (SET NULL).

**students** – PK `id` · `student_code` VARCHAR(30) UNIQUE · FK `user_id`→users.id (UNIQUE, CASCADE) · `full_name` · `email` · `course` · `department` · `semester` INT CHECK 1–12 · `academic_year` VARCHAR(20) · FK `class_id`→classes.id (SET NULL) · `created_at`.

**student_academic_records** – PK `id` · FK `student_id`→students.id (CASCADE) · FK `subject_id`→subjects.id (SET NULL, optional) · `semester` · `attendance_percentage` FLOAT CHECK 0–100 · `previous_semester_percentage` · `internal_marks` CHECK 0–100 · `assignment_marks` · `practical_marks` · `study_hours_per_day` CHECK 0–16 · `assignments_completed` INT · `previous_exam_marks` · `class_participation` (optional, 0–10) · `final_exam_marks` (optional actual result) · FK `created_by`→users.id · `created_at`.

**predictions** – PK `id` · FK `student_id`→students.id (CASCADE) · FK `predicted_by`→users.id · the 8 input columns · `predicted_marks` FLOAT CHECK 0–100 · `category` VARCHAR(30) · `model_name` · `created_at`.

**recommendations** – PK `id` · FK `prediction_id`→predictions.id (CASCADE) · FK `student_id`→students.id · `indicator` VARCHAR(60) · `message` TEXT · `severity` (info/medium/high) · `created_at`.

**uploaded_datasets** – PK `id` · `original_name` · `stored_name` UNIQUE (random file name) · FK `uploaded_by`→users.id · `row_count` · `status` (uploaded/invalid/validated/activated) · `validation_report` TEXT(JSON) · `training_report` TEXT(JSON) · `created_at`.

**activity_logs** – PK `id` · FK `user_id`→users.id (SET NULL) · `action` VARCHAR(60) · `details` VARCHAR(255) · `created_at`.

Relationships: user 1–1 student/teacher; class 1–N students; student 1–N records and predictions; prediction 1–N recommendations;
teacher 1–N subjects and classes.

*Design note:* category thresholds, support threshold and minimum R² are stored in `settings.json` (edited on Admin → Settings), not in a table,
so the required 10-table schema is unchanged.
