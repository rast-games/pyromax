from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any, TypeVar

from ..fsm.middleware import FSMContextMiddleware
from ..fsm.storage.base import BaseEventIsolation, BaseStorage
from ..fsm.storage.memory import DisabledEventIsolation, MemoryStorage
from ..fsm.strategy import FSMStrategy
from ..models import DataDict, DisconnectEvent, UnsupportedClientVersionEvent
from ..protocol import ErrorResponse
from .event import (
    UNHANDLED,
    UNKNOWN_UPDATE,
    MaxObject,
    ResolvedUpdate,
    Update,
    UpdateMaxEventObserver,
    skip,
)
from .middlewares.error import ErrorsMiddleware
from .middlewares.user_context import UserContextMiddleware
from .RawUpdateMode import RawUpdateMode, UpdateTranslationFailure
from .Router import Router

if TYPE_CHECKING:
    from ..core.client import MaxApi


# class DataDict(dict):
#     """Just helper class for data in notify method"""


class Dispatcher(Router):
    """Top-level router that starts update polling.

    Dispatcher extends Router and is intended to be the root object
    that receives updates from MaxApi and dispatches them to handlers.
    """

    def __init__(
        self,
        *,
        storage: BaseStorage | None = None,
        fsm_strategy: FSMStrategy = FSMStrategy.USER_IN_CHAT,
        events_isolation: BaseEventIsolation | None = None,
        disable_fsm: bool = False,
        name: str | None = None,
        concurrent_task_dispatch: bool = False,
        concurrent_task_count: int = 100,
        raw_update_mode: RawUpdateMode = RawUpdateMode.TRANSLATED_ONLY,
        **kwargs: Any,
    ) -> None:
        """Initialize the dispatcher.

        :param storage: BaseStorage instance to process.
        :type storage: BaseStorage | None
        :param fsm_strategy: FSMStrategy instance to process.
        :type fsm_strategy: FSMStrategy
        :param events_isolation: BaseEventIsolation instance to process.
        :type events_isolation: BaseEventIsolation | None
        :param disable_fsm: The disable fsm value.
        :type disable_fsm: bool
        :param name: The name value.
        :type name: str | None
        :param raw_update_mode: Select which protocol responses reach update outer
            middlewares. In ``ALL_RESPONSES`` mode, translation failures and
            ``ErrorResponse`` objects are dispatched as raw events without invoking
            domain handlers.
        :type raw_update_mode: RawUpdateMode
        :param kwargs: Keyword arguments forwarded to the wrapped callable.
        :type kwargs: Any
        """
        super().__init__(name=name)

        self._concurrent_task_dispatch = concurrent_task_dispatch
        self._concurrent_task_count = concurrent_task_count
        self.raw_update_mode = RawUpdateMode(raw_update_mode)

        self.update = UpdateMaxEventObserver(
            router=self, event_name="UPDATE", type_of_update=MaxObject
        )

        async def notify_wrapper(update: ResolvedUpdate, data: DataDict) -> Any:
            """Notify wrapper.

            :param update: Raw protocol update.
            :type update: Update
            :param data: Contextual data passed through the processing pipeline.
            :type data: DataDict
            :returns: The value returned by the wrapped callable or backend.
            :rtype: Any
            """
            resolved_update = data[ResolvedUpdate]
            data.update(
                {
                    type(resolved_update): resolved_update,
                }
            )
            result = await self.notify(resolved_update, data)
            if result is UNKNOWN_UPDATE:
                skip()
            return result

        self.update.register(notify_wrapper)

        self._errors_middleware = ErrorsMiddleware(self)
        self.update.outer_middleware(self._errors_middleware)

        self.update.outer_middleware(UserContextMiddleware())

        self.fsm = FSMContextMiddleware(
            storage=storage or MemoryStorage(),
            strategy=fsm_strategy,
            events_isolation=events_isolation or DisabledEventIsolation(),
        )

        if not disable_fsm:
            self.update.outer_middleware(self.fsm)

        self.__logger = logging.getLogger(
            "MaxDispatcher" + f"_{self.name}" if self.name else ""
        )

    async def _process_disconnect(
        self,
        event: DisconnectEvent,
        max_api: MaxApi,
    ) -> Any:
        """Dispatch a connection-loss event through the regular router pipeline."""
        event.as_(max_api)
        data: dict[str | type[Any], Any] = {
            type(max_api): max_api,
            DisconnectEvent: event,
        }
        data.update(max_api.workflow_data)
        data[DataDict] = data

        async def notify_disconnect(
            update: MaxObject,
            context: dict[str | type[Any], Any],
        ) -> Any:
            return await self.notify(
                update=update,
                data=context,
                event_types=["DISCONNECT"],
            )

        return await self._errors_middleware(notify_disconnect, event, data)

    async def _process_unsupported_client_version(
        self,
        event: UnsupportedClientVersionEvent,
        max_api: MaxApi,
    ) -> Any:
        """Dispatch an unsupported-version event through the router pipeline."""
        event.as_(max_api)
        data: dict[str | type[Any], Any] = {
            type(max_api): max_api,
            UnsupportedClientVersionEvent: event,
        }
        data.update(max_api.workflow_data)
        data[DataDict] = data

        async def notify_unsupported_version(
            update: MaxObject,
            context: dict[str | type[Any], Any],
        ) -> Any:
            return await self.notify(
                update=update,
                data=context,
                event_types=["UNSUPPORTED_CLIENT_VERSION"],
            )

        return await self._errors_middleware(
            notify_unsupported_version,
            event,
            data,
        )

    def get_lifecycle_listeners(
        self,
    ) -> tuple[
        Callable[[DisconnectEvent, MaxApi], Awaitable[Any]],
        Callable[[UnsupportedClientVersionEvent, MaxApi], Awaitable[Any]],
    ]:
        """Return reusable lifecycle listeners for a ``MaxApi`` instance.

        The listeners receive the emitting client as an argument, so these
        callables are not tied to one client and can be registered on several
        ``MaxApi`` instances at the same time.
        """
        return (
            self._process_disconnect,
            self._process_unsupported_client_version,
        )

    def _process_update_with_semaphore(
        self,
        update: Update,
        data: dict[Any, Any],
        max_api: MaxApi,
        semaphore: asyncio.Semaphore,
        semaphore_calls: set[asyncio.Task[None]],
    ) -> None:
        async def semaphore_wrapper(
            update: Update,
            data: dict[Any, Any],
            max_api: MaxApi,
            semaphore: asyncio.Semaphore,
        ) -> None:
            async with semaphore:
                await self._process_update(update, data, max_api)

        task = asyncio.create_task(semaphore_wrapper(update, data, max_api, semaphore))
        semaphore_calls.add(task)

        task.add_done_callback(semaphore_calls.discard)

    async def _process_update(
        self,
        update: Update,
        data: dict[Any, Any],
        max_api: MaxApi,
    ) -> None:
        if not await max_api.wait_until_ready():
            return
        update_observer = self.update

        response = await update_observer.wrap_outer_middleware(
            update_observer.update, update, data=data
        )

        handled = response is not UNHANDLED and response is not UNKNOWN_UPDATE
        self.__logger.debug(
            f'update %s was{"" if handled else "n`t"} handled: %s',
            update,
            handled,
        )

    async def start_polling(self, max_api: MaxApi) -> None:
        """Start reading updates and dispatch them to handlers.

        :param max_api: Initialized MaxApi instance.
        :type max_api: MaxApi
        """
        semaphore = asyncio.Semaphore(self._concurrent_task_count)
        semaphore_calls: set[asyncio.Task[None]] = set()

        context = {"max_api": max_api}

        disconnect_listener, unsupported_version_listener = (
            self.get_lifecycle_listeners()
        )

        max_api._add_disconnect_listener(disconnect_listener)
        max_api._add_unsupported_version_listener(unsupported_version_listener)
        try:
            update_translator, updates = max_api.listen_updates(context=context)
            async for update in updates:
                if max_api.shutdown_requested:
                    break
                resolved_update: MaxObject = update
                translation_failure: UpdateTranslationFailure | None = None
                if isinstance(update, ErrorResponse):
                    self.__logger.error("Failed to receive update: %s", update.error)
                    if self.raw_update_mode is RawUpdateMode.TRANSLATED_ONLY:
                        continue
                else:
                    self.__logger.debug("Received update: %s", update)
                    try:
                        resolved_update = update_translator(update)
                    except asyncio.CancelledError:
                        raise
                    except Exception as e:
                        self.__logger.exception(
                            "Failed to translate update: %s", update, exc_info=e
                        )
                        if self.raw_update_mode is RawUpdateMode.TRANSLATED_ONLY:
                            continue
                        translation_failure = UpdateTranslationFailure(exception=e)

                data: dict[type | TypeVar, Any] = {
                    type(max_api): max_api,
                    Update: update,
                    ResolvedUpdate: resolved_update,
                }
                if translation_failure is not None:
                    data[UpdateTranslationFailure] = translation_failure

                data.update(max_api.workflow_data)

                data[DataDict] = data
                if self._concurrent_task_dispatch:
                    self._process_update_with_semaphore(
                        update,
                        data,
                        max_api,
                        semaphore,
                        semaphore_calls,
                    )
                else:
                    await self._process_update(update, data, max_api)
        finally:
            max_api._remove_disconnect_listener(disconnect_listener)
            max_api._remove_unsupported_version_listener(unsupported_version_listener)
            tasks = tuple(semaphore_calls)
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            await self.fsm.close()
            await max_api.stop()
# ruff: noqa: N999
