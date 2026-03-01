import logging

from saga import OrderData, Step

logger = logging.getLogger(__name__)


class ShippingStep(Step):
    def __init__(self, *, should_fail: bool = False) -> None:
        self.should_fail = should_fail

    @property
    def name(self) -> str:
        return "Shipping"

    def do(self, data: OrderData) -> None:
        if self.should_fail:
            raise RuntimeError(
                f"shipping unavailable for address {data.address!r}"
            )

        data.tracking_number = f"TRACK-{data.order_id}"
        logger.info(
            "shipment created for order %s → tracking=%s",
            data.order_id, data.tracking_number,
        )

    def compensate(self, data: OrderData) -> None:
        logger.info(
            "cancelled shipment tracking=%s for order %s",
            data.tracking_number, data.order_id,
        )
        data.tracking_number = ""
