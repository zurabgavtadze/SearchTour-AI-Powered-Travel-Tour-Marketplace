from app.services.constraints import applicable_age_labels

def test_applicable_age_labels_13():
    assert applicable_age_labels(13) == ["all-ages", "6-plus", "12-plus"]

def test_applicable_age_labels_16():
    assert applicable_age_labels(16) == ["all-ages", "6-plus", "12-plus", "16-plus"]
