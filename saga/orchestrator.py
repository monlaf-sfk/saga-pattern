from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)



@dataclass
class Item:
    sku: str
    qty: int


@dataclass
class OrderData:
    order_id: str
    user_id: str
    items: list[Item]
    amount: float
    address: str
    payment_id: str = ""
    tracking_number: str = ""



class Step(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def do(self, data: OrderData) -> None:
        """Execute the forward action. Raise on failure."""

    @abstractmethod
    def compensate(self, data: OrderData) -> None:
        """Undo a previously completed forward action."""



@dataclass
class SagaResult:
    success: bool = True
    failed_step: str = ""
    error: str = ""
    compensated: list[str] = field(default_factory=list)
    compensate_error: str = ""


class Orchestrator:
    def __init__(self, steps: list[Step]) -> None:
        self._steps = steps

    def execute(self, data: OrderData) -> SagaResult:
        completed: list[Step] = []

        for step in self._steps:
            logger.info("executing step %r for order %s", step.name, data.order_id)
            try:
                step.do(data)
            except Exception as exc:
                logger.error("step %r failed: %s", step.name, exc)
                result = SagaResult(
                    success=False,
                    failed_step=step.name,
                    error=f"step {step.name!r} failed: {exc}",
                )
                result.compensated, result.compensate_error = self._compensate(
                    completed, data
                )
                return result

            completed.append(step)
            logger.info("step %r succeeded for order %s", step.name, data.order_id)

        return SagaResult(success=True)

    @staticmethod
    def _compensate(
        completed: list[Step], data: OrderData
    ) -> tuple[list[str], str]:
        compensated: list[str] = []
        first_error = ""

        for step in reversed(completed):
            logger.info("compensating step %r for order %s", step.name, data.order_id)
            try:
                step.compensate(data)
                compensated.append(step.name)
                logger.info("step %r compensated for order %s", step.name, data.order_id)
            except Exception as exc:
                logger.error("compensation of step %r failed: %s", step.name, exc)
                if not first_error:
                    first_error = f"compensation of step {step.name!r} failed: {exc}"

        return compensated, first_error
