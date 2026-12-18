import io

import pandas as pd

from app.models import UploadedDataset
from ml.generate_dataset import generate


def _upload(client, content: bytes, name="data.csv"):
    return client.post("/admin/datasets/upload", data={"file": (io.BytesIO(content), name)},
                       content_type="multipart/form-data")


def test_valid_csv_upload(admin_client):
    r = _upload(admin_client, generate(250).to_csv(index=False).encode())
    assert r.status_code == 302
    ds = UploadedDataset.query.first()
    assert ds.status == "validated" and ds.row_count == 250


def test_missing_columns_marked_invalid(admin_client):
    r = _upload(admin_client, generate(120).drop(columns=["internal_marks"]).to_csv(index=False).encode())
    assert r.status_code == 302 and UploadedDataset.query.first().status == "invalid"


def test_non_csv_rejected(admin_client):
    r = _upload(admin_client, b"hello", name="data.txt")
    assert r.status_code == 302 and UploadedDataset.query.count() == 0


def test_garbage_csv_is_invalid_not_crash(admin_client):
    r = _upload(admin_client, b"\xff\xfe\x00bad", name="data.csv")
    assert r.status_code == 302 and UploadedDataset.query.first().status == "invalid"


def test_teacher_cannot_upload(teacher_client):
    assert _upload(teacher_client, b"a,b\n1,2\n").status_code == 403


def test_activation_requires_trial_training(admin_client):
    _upload(admin_client, generate(250).to_csv(index=False).encode())
    ds = UploadedDataset.query.first()
    r = admin_client.post(f"/admin/datasets/{ds.id}/activate", follow_redirects=True)
    assert b"trial training" in r.data and UploadedDataset.query.first().status == "validated"


def test_trial_train_then_activate(admin_client):
    _upload(admin_client, generate(300).to_csv(index=False).encode())
    ds = UploadedDataset.query.first()
    admin_client.post(f"/admin/datasets/{ds.id}/train")
    assert UploadedDataset.query.first().training_report
    admin_client.post(f"/admin/datasets/{ds.id}/activate")
    assert UploadedDataset.query.first().status == "activated"


def test_dataset_detail_page(admin_client):
    _upload(admin_client, generate(150).to_csv(index=False).encode())
    ds = UploadedDataset.query.first()
    r = admin_client.get(f"/admin/datasets/{ds.id}")
    assert r.status_code == 200 and b"Validation report" in r.data
