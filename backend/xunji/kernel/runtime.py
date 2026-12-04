"""The scheduler. It owns the loop and every write to State."""

from collections.abc import AsyncIterator

from xunji.kernel.decision import Decision
from xunji.kernel.executor import Executor
from xunji.kernel.history import MessageHistory
from xunji.kernel.memory import LongTermMemory
from xunji.kernel.models import Action, Finish, HistoryEntry, KernelSignal, TaskInput, TaskState


class Runtime:
    def __init__(
        self,
        decision: Decision,
        executor: Executor,
        memory: LongTermMemory | None = None,
    ) -> None:
        self._decision = decision
        self._executor = executor
        self._memory = memory

    async def run(self, task: TaskInput) -> AsyncIterator[KernelSignal]:
        state = TaskState(
            goal=task.goal,
            requirements=task.requirements,
            constraints=task.constraints,
            max_steps=task.max_steps,
        )
        yield _exchange(
            "input",
            "任务进入 Runtime",
            {"goal": task.goal, "requirements": task.requirements, "constraints": task.constraints},
        )
        yield _exchange("runtime", "初始化 State", state.snapshot())
        while state.status == "running":
            if state.step >= state.max_steps:
                state.status = "limited"
                answer = _limit_answer(state)
                yield _exchange("runtime", "达到步数上限，停止", {"status": state.status, "answer": answer})
                yield _exchange("output", "最终输出", {"answer": answer, "status": state.status})
                yield KernelSignal(kind="answer", answer=answer, step=state.step)
                return
            state.step += 1
            yield _exchange("state", f"第 {state.step} 步读取 State", state.snapshot(), step=state.step)
            outcome, built = await self._decision.decide(state)
            if built is not None:
                yield _exchange(
                    "prompt",
                    "本轮行为说明",
                    {"instructions": built.instructions},
                    step=state.step,
                )
                yield _exchange(
                    "history",
                    "历史快照（与 State.history 同一份）",
                    {"entries": len(MessageHistory(state).snapshot())},
                    step=state.step,
                )
                yield _exchange(
                    "memory",
                    "检索长期记忆" if built.memory_hits else "检索长期记忆，没有命中",
                    {"hits": [hit.key for hit in built.memory_hits]},
                    step=state.step,
                )
                yield _exchange(
                    "context",
                    "组装模型输入，不写 State",
                    {
                        "messages": [
                            {"role": message.role, "content": message.content[:280]}
                            for message in built.messages
                        ]
                    },
                    step=state.step,
                )
            if isinstance(outcome, Finish):
                state.status = "finished"
                state.decisions.append("finish")
                MessageHistory(state).append(
                    HistoryEntry(step=state.step, thought=outcome.thought, answer=outcome.answer)
                )
                yield KernelSignal(kind="thought", step=state.step, thought=outcome.thought)
                if self._memory is not None and outcome.answer:
                    self._memory.store("last_answer", outcome.answer)
                    yield _exchange(
                        "memory",
                        "保存本次结论",
                        {"key": "last_answer", "value": outcome.answer},
                        step=state.step,
                    )
                yield _exchange(
                    "decision",
                    f"Finish：{outcome.answer}",
                    {"thought": outcome.thought, "answer": outcome.answer},
                    step=state.step,
                )
                yield _exchange("state", "写回结束状态", state.snapshot(), step=state.step)
                yield _exchange(
                    "output",
                    f"最终输出：{outcome.answer}",
                    {"answer": outcome.answer, "status": state.status},
                    step=state.step,
                )
                yield KernelSignal(kind="answer", step=state.step, answer=outcome.answer, thought=outcome.thought)
                return
            action: Action = outcome
            state.decisions.append(f"action:{action.name}")
            yield KernelSignal(
                kind="thought",
                step=state.step,
                thought=action.thought,
            )
            yield _exchange(
                "decision",
                f"Action {action.name}",
                {"thought": action.thought, "name": action.name, "arguments": action.arguments},
                step=state.step,
            )
            yield KernelSignal(
                kind="action",
                step=state.step,
                thought=action.thought,
                action_name=action.name,
                arguments=action.arguments,
            )
            yield _exchange(
                "registry",
                f"按名称查找 {action.name}",
                {"name": action.name},
                step=state.step,
            )
            yield _exchange("executor", "交给 Dispatcher", {"name": action.name}, step=state.step)
            result = await self._executor.execute(action)
            yield _exchange(
                "environment",
                f"工具触达外部环境：{result.output}",
                {"tool": action.name, "output": result.output},
                step=state.step,
            )
            state.observations.append(result.output)
            MessageHistory(state).append(
                HistoryEntry(
                    step=state.step,
                    thought=action.thought,
                    action_name=action.name,
                    arguments=action.arguments,
                    observation=result.output,
                )
            )
            yield KernelSignal(
                kind="observation",
                step=state.step,
                action_name=action.name,
                observation=result.output,
            )
            yield _exchange("state", "把观察写回 State", state.snapshot(), step=state.step)


def _exchange(module: str, summary: str, data: dict, step: int = 0) -> KernelSignal:
    return KernelSignal(kind="exchange", module=module, summary=summary, data=data, step=step)


def _limit_answer(state: TaskState) -> str:
    if state.observations:
        return f"已达到最大步数（{state.max_steps}）。最后一次观察：{state.observations[-1]}"
    return f"已达到最大步数（{state.max_steps}），没有得到观察。"

