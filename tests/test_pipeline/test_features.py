from pipeline.features import build_feature_vector, risk_level


def test_build_feature_vector_basic():
    emp = {
        "age": 35,
        "monthly_income": 6000,
        "over_time": "Yes",
        "years_at_company": 5,
    }
    df = build_feature_vector(emp)
    assert df.shape == (1, 23)
    assert df["over_time"].iloc[0] == 1
    assert df["age"].iloc[0] == 35.0
    assert df["monthly_income"].iloc[0] == 6000.0


def test_build_feature_vector_missing_fields():
    df = build_feature_vector({})
    assert df.shape == (1, 23)
    assert df["age"].iloc[0] == 0.0
    assert df["over_time"].iloc[0] == 0


def test_risk_level():
    assert risk_level(0.80) == "critical"
    assert risk_level(0.75) == "critical"
    assert risk_level(0.60) == "high"
    assert risk_level(0.50) == "high"
    assert risk_level(0.30) == "medium"
    assert risk_level(0.25) == "medium"
    assert risk_level(0.10) == "low"
    assert risk_level(0.0) == "low"
