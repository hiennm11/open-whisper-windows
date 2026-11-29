"""Push-to-talk state machine. No OS imports, so it is unit-testable."""

from collections.abc import Callable, Hashable
from dataclasses import dataclass


@dataclass(frozen=True)
class Mode:
    name: str
    language: str | None  # None = Whisper auto-detect


class PushToTalk:
    """Hold a bound key to record; release it to stop. One mode at a time."""

    def __init__(
        self,
        bindings: dict[Hashable, Mode],
        on_start: Callable[[Mode], None],
        on_stop: Callable[[Mode], None],
    ) -> None:
        self._bindings = bindings
        self._on_start = on_start
        self._on_stop = on_stop
        self._active: tuple[Hashable, Mode] | None = None

    def press(self, key: Hashable) -> None:
        mode = self._bindings.get(key)
        # Key auto-repeat sends many presses while held; also ignore a second
        # bound key pressed while another is already recording.
        if mode is None or self._active is not None:
            return
        self._active = (key, mode)
        self._on_start(mode)

    def release(self, key: Hashable) -> None:
        if self._active is None or self._active[0] != key:
            return
        _, mode = self._active
        self._active = None
        self._on_stop(mode)
