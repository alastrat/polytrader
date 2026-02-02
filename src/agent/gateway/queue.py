"""
Lane-based command queue for serial execution.

Key insight from Clawdbot architecture:
"Default to Serial, go for Parallel explicitly"

Each agent session has its own lane (queue). Tasks within a lane
execute serially, preventing race conditions. Only explicitly safe
operations run in parallel lanes.

Mental model shifts from "what do I need to lock?" to "what's safe to parallelize?"
"""

import asyncio
import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine, Optional
from uuid import UUID

logger = logging.getLogger(__name__)


@dataclass
class Task:
    """A task to be executed in a lane."""

    id: str
    agent_id: UUID
    func: Callable[..., Coroutine[Any, Any, Any]]
    args: tuple = field(default_factory=tuple)
    kwargs: dict = field(default_factory=dict)
    priority: int = 0
    created_at: float = field(default_factory=time.time)

    def __post_init__(self):
        if not self.id:
            self.id = f"{self.agent_id}-{self.created_at}"


@dataclass
class TaskResult:
    """Result of a task execution."""

    task_id: str
    success: bool
    result: Any = None
    error: Optional[str] = None
    execution_time_ms: float = 0


class LaneQueue:
    """
    Lane-based command queue for serial execution.

    Each agent session has its own dedicated lane. Tasks execute
    serially within a lane, but different agents' lanes can run
    concurrently (they don't share state).

    This is in contrast to async/await spaghetti - over-parallelization
    hurts reliability and brings debugging nightmares.
    """

    def __init__(self):
        self._lanes: dict[UUID, asyncio.Queue[Task]] = defaultdict(asyncio.Queue)
        self._workers: dict[UUID, asyncio.Task] = {}
        self._results: dict[str, asyncio.Future] = {}
        self._active_tasks: dict[UUID, Optional[str]] = {}
        self._lock = asyncio.Lock()

    async def enqueue(self, task: Task) -> Any:
        """
        Add task to agent's lane and wait for result.

        Args:
            task: The task to execute

        Returns:
            The result of the task execution
        """
        future = asyncio.get_event_loop().create_future()

        async with self._lock:
            self._results[task.id] = future
            await self._lanes[task.agent_id].put(task)
            self._ensure_worker(task.agent_id)

        logger.debug(f"Task {task.id} enqueued for agent {task.agent_id}")

        try:
            return await future
        finally:
            # Cleanup
            async with self._lock:
                self._results.pop(task.id, None)

    def _ensure_worker(self, agent_id: UUID):
        """Ensure a worker exists for this lane."""
        if agent_id not in self._workers or self._workers[agent_id].done():
            self._workers[agent_id] = asyncio.create_task(
                self._process_lane(agent_id),
                name=f"lane-worker-{agent_id}"
            )
            logger.debug(f"Started worker for agent {agent_id}")

    async def _process_lane(self, agent_id: UUID):
        """
        Process tasks serially for a single agent.

        This is the core of the lane-based architecture - tasks
        for the same agent NEVER run in parallel.
        """
        queue = self._lanes[agent_id]
        idle_timeout = 60.0  # Worker exits after 60s of no tasks

        while True:
            try:
                # Wait for next task with timeout
                task = await asyncio.wait_for(queue.get(), timeout=idle_timeout)

                self._active_tasks[agent_id] = task.id
                start_time = time.time()

                logger.info(f"Executing task {task.id} for agent {agent_id}")

                try:
                    # Execute the task
                    result = await task.func(*task.args, **task.kwargs)

                    execution_time = (time.time() - start_time) * 1000
                    logger.info(
                        f"Task {task.id} completed in {execution_time:.2f}ms"
                    )

                    # Set result on future
                    if task.id in self._results:
                        self._results[task.id].set_result(result)

                except Exception as e:
                    execution_time = (time.time() - start_time) * 1000
                    logger.error(
                        f"Task {task.id} failed after {execution_time:.2f}ms: {e}"
                    )

                    # Set exception on future
                    if task.id in self._results:
                        self._results[task.id].set_exception(e)

                finally:
                    self._active_tasks[agent_id] = None
                    queue.task_done()

            except asyncio.TimeoutError:
                # No tasks for idle_timeout, worker can exit
                logger.debug(f"Worker for agent {agent_id} idle, exiting")
                break
            except asyncio.CancelledError:
                logger.debug(f"Worker for agent {agent_id} cancelled")
                break
            except Exception as e:
                logger.error(f"Unexpected error in lane worker: {e}")
                # Continue processing other tasks
                continue

        # Cleanup
        async with self._lock:
            self._workers.pop(agent_id, None)

    def get_queue_length(self, agent_id: UUID) -> int:
        """Get number of pending tasks for an agent."""
        if agent_id in self._lanes:
            return self._lanes[agent_id].qsize()
        return 0

    def get_active_task(self, agent_id: UUID) -> Optional[str]:
        """Get the currently executing task ID for an agent."""
        return self._active_tasks.get(agent_id)

    async def shutdown(self):
        """Gracefully shutdown all workers."""
        logger.info("Shutting down lane queue...")

        # Cancel all workers
        for agent_id, worker in list(self._workers.items()):
            worker.cancel()
            try:
                await worker
            except asyncio.CancelledError:
                pass

        # Cancel all pending futures
        async with self._lock:
            for task_id, future in list(self._results.items()):
                if not future.done():
                    future.cancel()

        logger.info("Lane queue shutdown complete")
