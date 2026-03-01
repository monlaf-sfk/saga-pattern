import logging

from saga import OrderData, Step

logger = logging.getLogger(__name__)


class PaymentStep(Step):
    def __init__(self, *, should_fail: bool = False) -> None:
        self.should_fail = should_fail

    @property
    def name(self) -> str:
        return "Payment"

    def do(self, data: OrderData) -> None:
        if self.should_fail:
            raise RuntimeError(f"payment declined for order {data.order_id}")

        data.payment_id = f"PAY-{data.order_id}"
        logger.info(
            "charged %.2f for order %s → payment_id=%s",
            data.amount, data.order_id, data.payment_id,
        )

    def compensate(self, data: OrderData) -> None:
        logger.info(
            "refunding payment_id=%s for order %s",
            data.payment_id, data.order_id,
        )
        data.payment_id = ""
