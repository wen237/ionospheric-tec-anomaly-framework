"""Initialization is an explicit case choice; omitted legacy calls keep defaults."""
import numpy as np
import pytest

from src.statistical_clustering import kmeans_clustering as module
from src.workflow.scientific_case import load_case, ScientificCase, framework_threshold, framework_resolution


def test_only_confirmed_case_pins_initialization(monkeypatch):
    real = module.KMeans
    calls = []
    def capture(**kwargs):
        calls.append(kwargs)
        return real(**kwargs)
    monkeypatch.setattr(module, "KMeans", capture)
    x = np.array([[0,0,0,0], [0,1,0,0], [9,9,9,9], [9,8,9,9]], dtype=float)
    module.apply_kmeans_clustering(x)
    module.apply_kmeans_clustering(x, n_init=10)
    assert "n_init" not in calls[0]
    assert calls[1]["n_init"] == 10
    assert "n_init" not in load_case("afghanistan_2022").to_dict()["historical"]
    assert framework_threshold("afghanistan_2022", "D") == 3.0
    assert framework_threshold("tohoku_2011", "D") == 1.5
    for framework in ("A", "D"):
        r = framework_resolution("tohoku_2011", framework)
        assert r["cadence_hours"] == 2 and r["interpolation"] == "forbidden"


@pytest.mark.parametrize("value", [True, 0, -1, 1.5, "auto"])
def test_case_rejects_non_positive_integer_initialization(value):
    d = load_case("tohoku_2011").to_dict()
    d["historical"]["n_init"] = value
    with pytest.raises(ValueError):
        ScientificCase.from_dict(d)
