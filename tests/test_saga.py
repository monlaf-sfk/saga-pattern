from saga import Orchestrator, OrderData, Item, Step, SagaResult


def make_order() -> OrderData:
    return OrderData(
        order_id="ORD-1",
        user_id="USR-1",
        items=[Item(sku="ITEM-A", qty=1)],
        amount=99.99,
        address="123 Main St",
    )


class MockStep(Step):
    def __init__(
        self,
        step_name: str,
        *,
        do_err: bool = False,
        compensate_err: bool = False,
    ) -> None:
        self._name = step_name
        self._do_err = do_err
        self._compensate_err = compensate_err
        self.do_called = False
        self.compensate_called = False

    @property
    def name(self) -> str:
        return self._name

    def do(self, data: OrderData) -> None:
        self.do_called = True
        if self._do_err:
            raise RuntimeError(f"{self._name} failed")

    def compensate(self, data: OrderData) -> None:
        self.compensate_called = True
        if self._compensate_err:
            raise RuntimeError(f"{self._name} compensate failed")


class TrackingStep(Step):
    def __init__(self, inner: MockStep, order_log: list[str]) -> None:
        self._inner = inner
        self._order_log = order_log

    @property
    def name(self) -> str:
        return self._inner.name

    def do(self, data: OrderData) -> None:
        self._inner.do(data)

    def compensate(self, data: OrderData) -> None:
        self._order_log.append(self._inner.name)
        self._inner.compensate(data)


def test_all_steps_succeed():
    s1 = MockStep("A")
    s2 = MockStep("B")
    s3 = MockStep("C")

    result = Orchestrator([s1, s2, s3]).execute(make_order())

    assert result.success is True
    assert s1.do_called and s2.do_called and s3.do_called
    assert not (s1.compensate_called or s2.compensate_called or s3.compensate_called)


def test_second_step_fails_first_compensated():
    s1 = MockStep("Payment")
    s2 = MockStep("Inventory", do_err=True)
    s3 = MockStep("Shipping")

    result = Orchestrator([s1, s2, s3]).execute(make_order())

    assert result.success is False
    assert result.failed_step == "Inventory"
    assert s1.compensate_called          
    assert not s2.compensate_called      
    assert not s3.do_called             


def test_third_step_fails_compensated_in_reverse():
    compensation_order: list[str] = []

    s1 = TrackingStep(MockStep("Payment"), compensation_order)
    s2 = TrackingStep(MockStep("Inventory"), compensation_order)
    s3 = TrackingStep(MockStep("Shipping", do_err=True), compensation_order)

    result = Orchestrator([s1, s2, s3]).execute(make_order())

    assert result.success is False
    assert compensation_order == ["Inventory", "Payment"]  


def test_first_step_fails_nothing_to_compensate():
    s1 = MockStep("Payment", do_err=True)
    s2 = MockStep("Inventory")

    result = Orchestrator([s1, s2]).execute(make_order())

    assert result.success is False
    assert not s1.compensate_called
    assert not s2.do_called
    assert result.compensated == []


def test_compensation_error_reported():
    s1 = MockStep("Payment", compensate_err=True)
    s2 = MockStep("Inventory", do_err=True)

    result = Orchestrator([s1, s2]).execute(make_order())

    assert result.success is False
    assert "compensate failed" in result.compensate_error
