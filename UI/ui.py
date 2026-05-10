from rich.console import Console
from rich.theme import Theme
from rich.text import Text
from rich.rule import Rule

AGENT_THEME = Theme({
    # Core UI
    "default":          "white on default",
    "prompt":           "bold bright_white",
    "prompt.symbol":    "bold color(214)",       # Claude orange-ish accent

    # User / Assistant labels
    "user":             "bold cyan",
    "assistant":        "bold color(214)",        # warm amber — Claude brand

    # Text variants
    "dim":              "color(240)",
    "muted":            "italic color(244)",
    "highlight":        "bold bright_white",
    "accent":           "color(214)",

    # Status / feedback
    "info":             "bold color(39)",         # sky blue
    "success":          "bold color(76)",         # green
    "warning":          "bold color(214)",        # amber
    "error":            "bold color(196)",        # red

    # Code / technical
    "code":             "color(189) on color(236)",
    "code.border":      "color(240)",

    # Thinking / tool use
    "thinking":         "italic color(244)",
    "tool":             "bold color(147)",        # soft purple
    "tool.result":      "color(152)",

    # Spinner / loading
    "spinner":          "color(214)",
    "spinner.text":     "color(244)",

    # Borders / separators
    "border":           "color(240)",
    "border.title":     "bold color(214)",

    # Markdown-ish
    "markdown.h1":      "bold underline bright_white",
    "markdown.h2":      "bold color(214)",
    "markdown.h3":      "bold color(39)",
    "markdown.code":    "color(189)",
    "markdown.link":    "underline color(39)",
    "markdown.bullet":  "color(214)",
})

_console: Console | None = None
def get_console() -> Console:
    global _console
    if _console is None:
        _console = Console(theme=AGENT_THEME)
    return _console

class TUI:
    def __init__(self , _console: Console | None = None) -> None:
        self.console = _console if _console is not None else get_console()
        self.__assistant_stream_open = False

    def begin_assistant(self):
        self.console.print()
        self.console.print(Rule(Text("Assistant" , style="assistant") , style="assistant"))
        self.__assistant_stream_open = True


    
    def stream_assistant_delta(self , content: str) -> None:
        self.console.print(content , style="assistant" , end="" , markup=False)