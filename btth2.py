from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, EmailStr
from typing import Optional

app = FastAPI()

assets = [
    {
        "id": 1,
        "serial_number": "SN-MAC-01",
        "model": "MacBook Pro M3",
        "stock_available": 5,
        "status": "READY",
    },
    {
        "id": 2,
        "serial_number": "SN-DELL-02",
        "model": "Dell UltraSharp 27",
        "stock_available": 10,
        "status": "READY",
    },
    {
        "id": 3,
        "serial_number": "SN-THINK-03",
        "model": "ThinkPad X1 Carbon",
        "stock_available": 0,
        "status": "REPAIRING",
    },
]

allocations = []


class Asset(BaseModel):
    serial_number: str
    model: str = Field(..., min_length=2, max_length=255)
    stock_available: int = Field(..., ge=0)
    status: str


class Allocation(BaseModel):
    asset_id: int
    employee_email: EmailStr
    allocated_quantity: int = Field(..., gt=0)
    start_date: str
    duration_months: int = Field(..., ge=1, le=12)


# ================== ASSETS ==================


@app.post("/assets", status_code=status.HTTP_201_CREATED)
def create_asset(asset: Asset):
    if any(a["serial_number"] == asset.serial_number for a in assets):
        raise HTTPException(400, "Serial number already exists")

    if asset.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
        raise HTTPException(400, "Invalid status")

    new_asset = {"id": len(assets) + 1, **asset.model_dump()}
    assets.append(new_asset)
    return new_asset


@app.get("/assets")
def get_assets(
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    min_stock: Optional[int] = None,
):
    result = assets

    if keyword:
        result = [
            a
            for a in result
            if keyword.lower() in a["serial_number"].lower()
            or keyword.lower() in a["model"].lower()
        ]

    if status:
        result = [a for a in result if a["status"] == status]

    if min_stock is not None:
        result = [a for a in result if a["stock_available"] >= min_stock]

    return result


@app.get("/assets/{asset_id}")
def get_asset(asset_id: int):
    for asset in assets:
        if asset["id"] == asset_id:
            return asset
    raise HTTPException(404, "Asset not found")


@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, asset: Asset):
    for a in assets:
        if a["id"] == asset_id:
            a.update(asset.model_dump())
            return a
    raise HTTPException(404, "Asset not found")


@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):
    for a in assets:
        if a["id"] == asset_id:
            assets.remove(a)
            return {"message": "Deleted successfully"}
    raise HTTPException(404, "Asset not found")


# ================== ALLOCATIONS ==================


@app.post("/allocations", status_code=status.HTTP_201_CREATED)
def create_allocation(allocation: Allocation):
    asset = next((a for a in assets if a["id"] == allocation.asset_id), None)

    if not asset:
        raise HTTPException(404, "Asset not found")

    if asset["status"] != "READY":
        raise HTTPException(400, "Asset is not ready")

    if allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(400, "Not enough stock")

    asset["stock_available"] -= allocation.allocated_quantity

    new_allocation = {"id": len(allocations) + 1, **allocation.model_dump()}

    allocations.append(new_allocation)
    return new_allocation


@app.get("/allocations")
def get_allocations():
    return allocations