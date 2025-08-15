from fastapi.testclient import TestClient
from app.main import app
from app.data import DataStore
from app.models import VaccinationRecord

# Usamos un store de prueba para no depender de Internet
class DummyStore(DataStore):
    def __init__(self):
        super().__init__()
        self._by_year = {
            2000: VaccinationRecord(country="Panama", indicator="SH.IMM.MEAS", year=2000, value=80.0),
            2001: VaccinationRecord(country="Panama", indicator="SH.IMM.MEAS", year=2001, value=85.0),
        }

def test_endpoints_with_dummy_store(monkeypatch):
    app.state.store = DummyStore()
    client = TestClient(app)

    # /vacunas
    r = client.get("/vacunas")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list) and len(data) == 2

    # /vacunas/{anio}
    r = client.get("/vacunas/2001")
    assert r.status_code == 200
    assert r.json()["value"] == 85.0

    r = client.get("/vacunas/1999")
    assert r.status_code == 404

    # /vacunas/provincia/{nombre}
    r = client.get("/vacunas/provincia/Panam%C3%A1?anio=2000")
    assert r.status_code == 200
    # valor simulado dentro de rango 0..100
    v = r.json()["value"]
    assert v is None or (0.0 <= v <= 100.0)

    r = client.get("/vacunas/provincia/NoExiste")
    assert r.status_code == 404