from __future__ import annotations
import os
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from .data import DataStore
from .models import VaccinationRecord
from .provinces import PROVINCES

app = FastAPI(
    title="API SH.IMM.MEAS Panamá (GET-only)",
    description="Cobertura de vacunación contra sarampión (12–23 meses). Fuente: Banco Mundial.",
    version="1.0.0",
)

# Cargamos el store en app.state
app.state.store = DataStore()

@app.on_event("startup")
async def load_data():
    await app.state.store.refresh()

@app.get("/", include_in_schema=False)
def root():
    return JSONResponse({"message": "Consulta /vacunas, /vacunas/{anio} o /vacunas/provincia/{nombre}"})


# 1) GET /vacunas -> todos los registros
@app.get("/vacunas", response_model=list[VaccinationRecord])
def get_all():
    return app.state.store.all()


# 2) GET /vacunas/{anio} -> registro del año
@app.get("/vacunas/{anio}", response_model=VaccinationRecord)
def get_by_year(anio: int):
    rec = app.state.store.by_year(anio)
    if not rec:
        raise HTTPException(status_code=404, detail="Año no encontrado")
    return rec


# 3) GET /vacunas/provincia/{nombre}
#    Devuelve:
#     - si 'anio' viene, solo el dato de ese año
#     - si no viene, la serie completa simulada para esa provincia
@app.get("/vacunas/provincia/{nombre}")
def get_by_province(nombre: str, anio: int | None = Query(None, ge=1900, le=2100)):
    # Normaliza el nombre de provincia (case-insensitive)
    prov_match = next((p for p in PROVINCES if p.lower() == nombre.strip().lower()), None)
    if not prov_match:
        raise HTTPException(status_code=404, detail="Provincia no reconocida")

    if anio is not None:
        rec = app.state.store.province_year(prov_match, anio)
        if not rec:
            raise HTTPException(status_code=404, detail="Año no encontrado")
        return rec
    else:
        return app.state.store.province_all(prov_match)