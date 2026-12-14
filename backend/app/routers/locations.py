from fastapi import APIRouter

from app.locations import CITIES
from app.schemas import AreaOut, CityOut

router = APIRouter(prefix="/api/v1", tags=["locations"])


@router.get("/locations", response_model=list[CityOut], operation_id="listLocations")
def list_locations() -> list[CityOut]:
    return [
        CityOut(
            key=c.key,
            ru=c.ru,
            kk=c.kk,
            area_kind=c.area_kind,
            areas=[AreaOut(key=a.key, ru=a.ru, kk=a.kk) for a in c.areas],
        )
        for c in CITIES
    ]
