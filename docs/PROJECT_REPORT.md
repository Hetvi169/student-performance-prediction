# BCA INTERNSHIP PROJECT REPORT (draft you must complete and personalise)
Sections marked **[YOU MUST FILL]** need your real details. Do not invent certificates, screenshots or results – take screenshots of your own running system and quote only the numbers your own run prints.
Convert this file to Word/PDF (e.g. open in VS Code, copy to Word, or `pandoc PROJECT_REPORT.md -o report.docx`).

## 1. Cover Page  **[YOU MUST FILL]**
Project title: Student Performance Prediction System Using Python, Machine Learning and Flask
Submitted by: (name, enrolment no.) · Course: BCA Semester 6 · University/College: … · Guide: … · Organisation (internship): … · Academic year: …

## 2. Certificate  **[YOU MUST FILL]**
To be issued and signed by your college guide / internship organisation. Do not write or sign it yourself.

## 3. Declaration  **[YOU MUST FILL]**
"I hereby declare that this project work is my own work and has not been submitted elsewhere…" (sign and date yourself).

## 4. Acknowledgement  **[YOU MUST FILL]**
Thank your guide, internship mentor, college, family (write in your own words).

## 5. Abstract
Educational institutions hold large amounts of student data but often notice weak performance only after examinations. This project develops a web-based
Student Performance Prediction System using Python, Flask, MySQL and scikit-learn. Using eight academic indicators – attendance, previous semester percentage, internal,
assignment and practical marks, study hours, assignments completed and previous exam marks – a regression model estimates final examination marks (0–100). Three algorithms
(Linear Regression, Decision Tree, Random Forest) are trained inside leakage-free pipelines and compared with MAE, MSE, RMSE and R². The system provides role-based
dashboards for administrators, teachers and students, rule-based study recommendations, interactive Chart.js analytics and PDF/CSV reports. Predictions are presented only as estimates.

## 6. Introduction
Data-driven academic monitoring helps teachers support students early. Machine learning can learn patterns from historical records and give an estimate for new students.
The system combines a database-backed management application with a trained ML model.

## 7. Problem Statement
Manual monitoring of attendance, internal marks and assignments is slow and subjective; struggling students are identified late; there is no consolidated view or study guidance.

## 8. Project Objectives
1. Store and manage student academic data securely. 2. Predict expected final marks using ML. 3. Classify predictions into performance categories (configurable).
4. Identify students who may need additional support. 5. Give explainable study recommendations. 6. Provide dashboards, analytics and reports for three roles.
7. Allow validated retraining with new datasets.

## 9. Existing System
Paper/Excel mark sheets; no prediction; no role-based access; reports prepared manually; limited analysis.

## 10. Proposed System
Web application with authentication and role-based access, centralised MySQL database, ML prediction engine, recommendation rules, analytics charts, report generation and dataset management.

## 11. Feasibility Study
* **Technical** – all tools are open-source Python libraries; runs on an ordinary laptop. * **Economic** – no licence cost. * **Operational** – simple browser interface; minimal training.
* **Legal/ethical** – only academic indicators used, no identifiers in the model, predictions flagged as estimates, real data only with institutional permission.

## 12. Hardware and Software Requirements
Hardware: 4 GB RAM (8 GB recommended), 2 GHz dual-core CPU, 1 GB free disk. Software: Windows 10/11, Python 3.14 (64-bit), MySQL 8, VS Code, modern browser, packages in `requirements.txt`.

## 13. System Architecture
See `docs/ARCHITECTURE.md` §1 (Browser → Flask blueprints → services/queries → MySQL and ML model). Insert exported diagram.

## 14. DFD Level 0 – see `docs/ARCHITECTURE.md` §3.
## 15. DFD Level 1 – see `docs/ARCHITECTURE.md` §4.
## 16. Use Case Diagram – see `docs/ARCHITECTURE.md` §5.
## 17. Activity Diagram – see `docs/ARCHITECTURE.md` §6.
## 18. ER Diagram – see `docs/DATABASE_DESIGN.md`.
## 19. Database Design – table-by-table description in `docs/DATABASE_DESIGN.md`.

## 20. Module Descriptions
1 Authentication & authorisation · 2 Admin dashboard · 3 Student management (CRUD, search, filter, CSV import/export) · 4 Teacher management (approval, assignments) ·
5 Academic data management (validated numeric fields) · 6 ML engine · 7 Prediction · 8 Performance analysis (6 charts) · 9 Recommendation engine ·
10 Prediction history (filter, compare, delete) · 11 Reports (PDF/CSV/print) · 12 Dataset management (upload, validate, trial train, activate).

## 21. Machine Learning Algorithms
* **Linear Regression** – fits `marks = b0 + b1·x1 + …`; fast, interpretable.
* **Decision Tree Regressor** – splits data with if-else rules; can overfit (depth limited to 6).
* **Random Forest Regressor** – 200 trees averaged; robust to noise.
Pipeline: median imputer → StandardScaler → model. 80/20 split, 5-fold CV, metrics MAE, MSE, RMSE, R², best = lowest test RMSE.

## 22. Implementation Details
Application factory with blueprints; SQLAlchemy models; `services.py` pure logic (validation, categories, recommendations); `queries.py` access scoping; Joblib model loaded and cached;
ReportLab for PDF; Chart.js for charts; Flask-WTF CSRF; Flask-Login sessions. See the README structure and source code.

## 23. Screenshots  **[YOU MUST FILL]**
Run the system and capture: login, admin dashboard, student list, add student, teacher management, record form, prediction form, result, analysis, history, recommendations, dataset page, reports, profile, student dashboard.

## 24. Testing and Test Cases
Automated tests are in `tests/`. Manual test table (fill the *Actual result* column from your own execution):
| ID | Test | Input | Expected | Actual |
|---|---|---|---|---|
| T1 | Valid login | admin + correct password | Admin dashboard opens | |
| T2 | Invalid login | wrong password | Error message, no login | |
| T3 | Role access | student opens /admin/dashboard | 403 page | |
| T4 | Teacher scope | teacher opens student of another class | 403 page | |
| T5 | Add student | valid data | Student saved, listed | |
| T6 | Invalid record | attendance 150 | Rejected with message | |
| T7 | Prediction | valid inputs | Marks 0–100, category, history row | |
| T8 | Invalid prediction | study hours −2 | Rejected | |
| T9 | CSV upload | file missing a column | Marked invalid | |
| T10 | PDF report | student report | Valid PDF downloads | |

## 25. Results and Discussion
Run `python -m ml.train_model` and paste your own table. Example from one development run on the **synthetic** dataset (600 rows, 480 train / 120 test):
| Model | MAE | RMSE | R² |
|---|---|---|---|
| Linear Regression | 3.07 | 3.99 | 0.83 |
| Decision Tree | 4.70 | 5.76 | 0.65 |
| Random Forest | 3.18 | 4.06 | 0.83 |
These values describe synthetic data only and say nothing about accuracy on real students. Re-run and report your own numbers; if you use real data, report those instead.

## 26. Limitations
Synthetic demo data; limited feature set; estimates only; no automatic data feeds; needs internet for CDN assets; single-institution scope.

## 27. Future Enhancements
Real institutional data; more algorithms and hyper-parameter tuning; feature-importance/explainability; email/SMS alerts; attendance integration; cloud deployment; mobile app; multilingual UI.

## 28. Conclusion
The system demonstrates an end-to-end, role-based, ML-assisted academic monitoring tool that remains transparent (estimates, explained recommendations) and secure.

## 29. References
1. Flask documentation – https://flask.palletsprojects.com 2. scikit-learn documentation – https://scikit-learn.org 3. Flask-SQLAlchemy – https://flask-sqlalchemy.palletsprojects.com
4. Bootstrap 5 – https://getbootstrap.com 5. Chart.js – https://www.chartjs.org 6. ReportLab user guide – https://docs.reportlab.com 7. MySQL reference manual – https://dev.mysql.com/doc
8. Pandas documentation – https://pandas.pydata.org  (add your college textbooks and any papers you actually read)
