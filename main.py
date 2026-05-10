import sys
from UI.ui import TUI, get_console
from agent.agent import Agent
from agent.events import AgentEventType
import asyncio
import click


console = get_console()

class CLI:
    def __init__(self):
        self.agent: Agent | None = None
        self.console = console
        self.tui = TUI(console)
    async def run_signals(self , messege: str) -> str | None:
        async with Agent() as agent:
            self.agent = agent
            return await self._process_messege(messege)
    def _print_error(self, message: str) -> None:
        self.console.print(message, style="error", markup=False)
    async def _process_messege(self , messege: str) -> str | None:
        if self.agent is None:
            self._print_error("Agent is not initialized.")
            return None
        assistant_streaming = False
        final_resp: str | None = None
        async for event in self.agent.run(messege):
            if event.type == AgentEventType.TEXT_DELTA:
                content = event.data.get("content" , "")
                if not assistant_streaming:
                    self.tui.begin_assistant()
                    assistant_streaming = True
                self.tui.stream_assistant_delta(content)
            elif event.type == AgentEventType.AGENT_ERROR:
                err = event.data.get("error", "Unknown error")
                if assistant_streaming:
                    self.console.print()
                self._print_error(str(err))
                return None
            elif event.type == AgentEventType.AGENT_FINISHED:
                final_resp = event.data.get("response")

        # after streaming finishes, return whatever we captured
        return final_resp



    

@click.command()
@click.argument("prompt" , required=False)
def main(
    prompt : str | None,
):
    cli = CLI()
    message = prompt if prompt is not None else "HI"
    try:
        result = asyncio.run(cli.run_signals(message))
    except Exception as exc:
        cli._print_error(f"Unexpected error: {exc}")
        sys.exit(1)
    if result is None:
        sys.exit(1)

if __name__ == "__main__":
    main()
