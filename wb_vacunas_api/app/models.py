from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field

class VaccinationRecord(BaseModel):
    country: str = Field(..., examples=["Panama"])
    indicator: str = Field(..., examples=["SH.IMM.MEAS"])
    year: int = Field(..., ge=1900, le=2100)
    value: Optional[float] = Field(None, ge=0.0, le=100.0, description="Cobertura % (0-100) o null si no hay dato")
    unit: str = "%"