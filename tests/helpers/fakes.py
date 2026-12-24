from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any


@dataclass
class MapperCall:
    method: type[Any]
    kwargs: dict[str, Any]


class FakeMapper:
    def __init__(self, result: Any = None) -> None:
        self.result = result
        self.calls: list[MapperCall] = []

    async def call_method(self, method: type[Any], **kwargs: Any) -> Any:
        self.calls.append(MapperCall(method, kwargs))
        return self.result


class FakeApi(SimpleNamespace):
    def __init__(self, result: Any = None) -> None:
        super().__init__(mapper=FakeMapper(result))
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def __call__(self, **kwargs: Any) -> Any:
        self.calls.append(("__call__", kwargs))
        return self.mapper.result

    def __getattr__(self, name: str):
        async def call(**kwargs: Any) -> Any:
            self.calls.append((name, kwargs))
            return self.mapper.result

        return call
