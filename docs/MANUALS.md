# User Manual and Admin Manual

## Admin manual
1. **First login** – username `admin`, password printed by `scripts/init_db.py`. Change it in *My Profile*.
2. **Classes** (sidebar → Classes): add e.g. *BCA Sem 6*, division *A*.
3. **Subjects**: add code, name, semester.
4. **Teachers**: *Add teacher* (or approve a self-registered one with *Approve*). In *Edit*, assign subjects and classes. A teacher sees only students of assigned classes.
5. **Students**: *Add student* (Student ID becomes the login username; you set the initial password), or *Import CSV*
   (columns `student_code, full_name, email, department, semester, academic_year`, optional `course, class_name, division`). Export is also available.
6. **Dashboard**: totals, averages, 4 charts, recent activity.
7. **Datasets & Model**: upload CSV → read validation report → *Run trial training* (live model unchanged) → compare MAE/MSE/RMSE/R² →
   *Activate* only if satisfied. The old model is backed up; activation is refused if R² is below the minimum set in Settings.
8. **Settings**: edit category thresholds (must be strictly decreasing), the "may need support" threshold and the minimum R².
9. **Activity logs**: who did what and when.
10. **Reports**: student, progress, prediction, class and semester reports as PDF / CSV / print.

## Teacher manual
1. Register at `/register`; wait for approval; log in.
2. **Academic Records** → open a student → *Add academic record* (attendance, marks, study hours, etc. – all validated).
3. **Predict Performance**: choose a student (form pre-fills from the latest record), adjust values if needed, submit.
4. Read the estimated marks, category, chart and recommendations (each names the indicator that triggered it).
5. **Prediction History**: filter, open, compare two predictions of the same student, delete if needed.
6. **Support list** shows students who *may* need extra help and why; use it as a prompt for a conversation, not a verdict.
7. **My Classes / Reports**: class averages and downloadable reports.

## Student manual
1. Log in with your Student ID and the password given by the admin; change it in *My Profile*.
2. **Dashboard**: details, attendance, internal marks, latest predicted performance, charts, study recommendations, recent predictions.
3. **Performance Analysis**: six interactive charts. **Prediction History**: all previous predictions. **Reports**: download your own reports.
4. Remember: a prediction is an estimate to help planning your study, not your final result.
