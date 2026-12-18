# Architecture, Workflow and Diagrams
Render the Mermaid blocks at https://mermaid.live (or the VS Code "Markdown Preview Mermaid Support" extension) and export PNGs for your report.

## 1. Layered architecture
```mermaid
flowchart LR
  B[Browser: HTML, Bootstrap 5, Chart.js] -->|HTTP + CSRF token| F[Flask app: Blueprints]
  F --> S[services.py: validation, categories, recommendations]
  F --> Q[queries.py: access control + chart data]
  F --> ML[ml/predict.py: Joblib pipeline]
  F --> R[reports: ReportLab PDF / CSV]
  Q --> D[(MySQL via Flask-SQLAlchemy)]
  F --> D
  T[ml/train_model.py] --> M[(best_model.joblib)]
  ML --> M
```

## 2. Overall workflow
1. Admin sets up classes, subjects, teachers, students. 2. Teacher enters academic records.
3. Teacher submits the prediction form → server validates → pipeline predicts → value clipped to 0–100 → category from configurable thresholds
→ saved in `predictions` + rule-based `recommendations`. 4. Result page shows marks, category, charts, recommendations and the "ML-based estimate" notice.
5. Student sees only own data. 6. Reports are generated on demand. 7. Admin can retrain with a new CSV (trial → review → activate).

## 3. DFD Level 0
```mermaid
flowchart LR
  A[Admin] -->|manage users, data, datasets, settings| P((Student Performance Prediction System))
  T[Teacher] -->|academic records, prediction requests| P
  S[Student] -->|login, view requests| P
  P -->|dashboards, reports| A
  P -->|predictions, recommendations, reports| T
  P -->|own performance, charts, suggestions| S
```

## 4. DFD Level 1
```mermaid
flowchart TB
  U[Users] --> P1[1. Authentication]
  P1 --> D1[(users)]
  A[Admin] --> P2[2. Manage students/teachers/classes]
  P2 --> D2[(students, teachers, classes, subjects)]
  T[Teacher] --> P3[3. Academic records]
  P3 --> D3[(student_academic_records)]
  T --> P4[4. Prediction engine]
  D3 --> P4
  M[(ML model)] --> P4
  P4 --> D4[(predictions)]
  P4 --> P5[5. Recommendation engine]
  P5 --> D5[(recommendations)]
  D4 --> P6[6. Analytics and reports]
  D3 --> P6
  P6 --> U
  A --> P7[7. Dataset and model management]
  P7 --> D6[(uploaded_datasets)]
  P7 --> M
```

## 5. Use-case diagram
```mermaid
flowchart LR
  Admin((Admin)) --> U1[Manage students & teachers]
  Admin --> U2[Approve teachers]
  Admin --> U3[Upload dataset / retrain model]
  Admin --> U4[Settings & logs]
  Teacher((Teacher)) --> U5[Add academic records]
  Teacher --> U6[Predict performance]
  Teacher --> U7[View class performance & support list]
  Student((Student)) --> U8[View own dashboard, history, recommendations]
  Admin --> U9[Generate reports]
  Teacher --> U9
  Student --> U9
```

## 6. Activity diagram – prediction
```mermaid
flowchart TD
  A([Teacher logged in]) --> B[Select student]
  B --> C[Form pre-filled from latest record]
  C --> D[Submit]
  D --> E{Valid input and allowed student?}
  E -- No --> F[Show errors] --> C
  E -- Yes --> G[Model predicts marks]
  G --> H[Clip to 0-100]
  H --> I[Find category]
  I --> J[Generate recommendations]
  J --> K[(Save prediction + recommendations)]
  K --> L[Show result, chart, notice]
```

## 7. Machine-learning workflow
1. Load CSV → 2. check columns, missing values, duplicates, impossible values → 3. clean (duplicates removed, impossible values → missing, rows without target dropped)
→ 4. choose 8 numeric features (no names/IDs/emails) → 5. **train/test split (80/20) first** → 6. Pipeline = median imputer → StandardScaler → model
(so preprocessing is fitted only on training data: no data leakage) → 7. 5-fold cross-validation on the training set → 8. fit, evaluate on the untouched test set with MAE, MSE, RMSE, R²
→ 9. choose the lowest-RMSE model → 10. save with Joblib → 11. Flask loads it and predicts, clipping to 0–100.

Beginner explanations: *Linear Regression* fits a straight-line formula; *Decision Tree* asks a series of yes/no questions on the inputs;
*Random Forest* averages many trees to be more stable. *R²* near 1 means the model explains most of the variation; *MAE* is the average error in marks.

## 8. Development roadmap and estimates (part-time student)
| Phase | Work | Estimate |
|---|---|---|
| 1–2 | Requirements, architecture, folders | 1 day |
| 3 | Environment + packages | 0.5 day |
| 4–6 | Dataset, preprocessing, training, evaluation | 2 days |
| 7–9 | Database, Flask setup, authentication/roles | 2 days |
| 10–12 | Dashboards, student/teacher management, records | 4 days |
| 13–15 | Prediction, recommendations, charts | 3 days |
| 16–17 | History, reports, dataset upload/retrain | 3 days |
| 18–19 | Testing, UI polish | 3 days |
| 20 | Documentation, viva preparation | 4 days |
| | **Total ≈ 22–25 working days** | |

## 9. Requirements clarified / conflicts resolved
* *Teacher scope*: teachers see only students of classes assigned to them (admin assigns).
* *"Average student marks"*: shown as average internal marks and average predicted marks.
* *"Students requiring support"*: latest prediction below a configurable threshold (default 50) or attendance below 75%, always shown with the reason.
* *Class participation, subject-wise scores*: stored in records but not used by the model (the required prediction form has 8 inputs).
* *Student login*: Student ID is the username; the admin sets the initial password.
* *Thresholds*: stored in `settings.json`, keeping the specified 10 tables.
