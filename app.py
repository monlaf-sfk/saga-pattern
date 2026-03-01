import logging
import uvicorn
from pydantic import BaseModel
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from saga import Orchestrator, OrderData, Item
from steps import PaymentStep, InventoryStep, ShippingStep

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")

app = FastAPI(title="Saga Checkout")

checkout_saga = Orchestrator([
    PaymentStep(),
    InventoryStep(),
    ShippingStep(),
])


class ItemIn(BaseModel):
    sku: str
    qty: int


class CheckoutRequest(BaseModel):
    order_id: str
    user_id: str
    items: list[ItemIn]
    amount: float
    address: str


@app.post("/checkout")
def checkout(req: CheckoutRequest):
    data = OrderData(
        order_id=req.order_id,
        user_id=req.user_id,
        items=[Item(sku=i.sku, qty=i.qty) for i in req.items],
        amount=req.amount,
        address=req.address,
    )

    result = checkout_saga.execute(data)

    resp: dict = {
        "success": result.success,
        "order_id": data.order_id,
    }

    if result.success:
        resp["payment_id"] = data.payment_id
        resp["tracking_number"] = data.tracking_number
    else:
        resp["error"] = result.error
        resp["compensated"] = result.compensated
        if result.compensate_error:
            resp["compensate_error"] = result.compensate_error

    status = 200 if result.success else 409
    return JSONResponse(content=resp, status_code=status)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
