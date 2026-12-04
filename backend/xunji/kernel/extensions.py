"""Optional pieces from the architecture diagram. They stay out of the loop for now."""

from xunji.kernel.models import TaskState


class CheckpointStore:
    """Save and restore State. Not called by Runtime in this pass."""

    def save(self, state: TaskState) -> str:
        raise NotImplementedError("检查点还没有接到 Runtime。")

    def load(self, checkpoint_id: str) -> TaskState:
        raise NotImplementedError("检查点还没有接到 Runtime。")


class Planner:
    """Would break a goal into steps before Runtime. The loop does not call it yet."""

    def plan(self, goal: str) -> list[str]:
        return [goal]
