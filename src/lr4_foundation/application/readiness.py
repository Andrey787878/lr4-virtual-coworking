"""Прикладной сценарий проверки готовности приложения."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class ReadinessPort(Protocol):
    """Исходящий порт проверки доступности общей базы и её схемы."""

    def check(self) -> ReadinessResult: ...


@dataclass(frozen=True, slots=True)
class ReadinessResult:
    ready: bool
    schema_version: str | None = None


class CheckReadiness:
    """Делегирует проверку состояния базы адаптеру через объявленный порт."""

    def __init__(self, port: ReadinessPort) -> None:
        self._port = port

    def execute(self) -> ReadinessResult:
        return self._port.check()
