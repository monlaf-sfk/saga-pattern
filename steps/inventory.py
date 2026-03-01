import logging

from saga import OrderData, Step

logger = logging.getLogger(__name__)


class InventoryStep(Step):
    def __init__(self, *, should_fail: bool = False) -> None:
        self.should_fail = should_fail

    @property
    def name(self) -> str:
        return "Inventory"

    def do(self, data: OrderData) -> None:
        if self.should_fail:
            raise RuntimeError(f"item out of stock for order {data.order_id}")

        for item in data.items:
            logger.info(
                "reserved %d × %s for order %s",
                item.qty, item.sku, data.order_id,
            )

    def compensate(self, data: OrderData) -> None:
        for item in data.items:
            logger.info(
                "released %d × %s for order %s",
                item.qty, item.sku, data.order_id,
            )
