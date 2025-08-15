from __future__ import annotations
import json, pathlib, hashlib
from typing import Dict, List, Optional
import httpx
from .models import VaccinationRecord
from .provinces import PROVINCES

BASE = "https://api.worldbank.org/v2/country/PAN/indicator/SH.IMM.MEAS"
CACHE = pathlib.Path(__file__).with_name("cache_sh_imm_meas_pan.json")

class DataStore:
    """Carga, normaliza y sirve los datos de la API del Banco Mundial."""
    def __init__(self) -> None:
        self._by_year: Dict[int, VaccinationRecord] = {}
        self.indicator = "SH.IMM.MEAS"
        self.country = "Panama"

    async def refresh(self) -> None:
        # intenta cache local
        if CACHE.exists():
            try:
                with CACHE.open("r", encoding="utf-8") as f:
                    raw = json.load(f)
                self._load_from_raw(raw)
                return
            except Exception:
                pass  # si el cache está roto, seguimos

        # descarga todo (per_page grande para evitar paginado)
        url = f"{BASE}?format=json&per_page=20000"
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.get(url)
            r.raise_for_status()
            data = r.json()

        # guarda cache y carga
        try:
            with CACHE.open("w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        self._load_from_raw(data)

    def _load_from_raw(self, raw: list) -> None:
        # World Bank devuelve [meta, resultados]
        results = raw[1] if isinstance(raw, list) and len(raw) > 1 else []
        by_year: Dict[int, VaccinationRecord] = {}
        for row in results:
            try:
                year = int(row["date"])
                value = row["value"]
                if value is not None:
                    value = float(value)
                    # clamp por seguridad
                    value = max(0.0, min(100.0, value))
                rec = VaccinationRecord(
                    country=row["country"]["value"] if row.get("country") else self.country,
                    indicator=row["indicator"]["id"] if row.get("indicator") else self.indicator,
                    year=year,
                    value=value,
                )
                by_year[year] = rec
            except Exception:
                continue
        # guarda ordenado por año
        self._by_year = dict(sorted(by_year.items(), key=lambda kv: kv[0]))

    # --------- Lecturas ----------
    def all(self) -> List[VaccinationRecord]:
        return list(self._by_year.values())

    def by_year(self, year: int) -> Optional[VaccinationRecord]:
        return self._by_year.get(year)

    # --------- Simulación por provincia ----------
    @staticmethod
    def _delta(province: str, year: int) -> float:
        """
        Delta determinístico por provincia/año para 'simular' cobertura provincial
        en ausencia de datos regionales. Varía aprox ±3.5 puntos.
        """
        h = hashlib.sha1(f"{province}|{year}".encode()).hexdigest()
        n = int(h[:4], 16)  # 0..65535
        return (n / 65535.0) * 7.0 - 3.5  # [-3.5, +3.5]

    def province_year(self, province: str, year: int) -> Optional[VaccinationRecord]:
        base = self.by_year(year)
        if not base:
            return None
        v = base.value
        if v is None:
            pv = None
        else:
            pv = max(0.0, min(100.0, v + self._delta(province, year)))
        return VaccinationRecord(
            country=f"{self.country} - {province}",
            indicator=self.indicator,
            year=year,
            value=pv,
        )

    def province_all(self, province: str) -> List[VaccinationRecord]:
        return [self.province_year(province, y.year) for y in self.all()]