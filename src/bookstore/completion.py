"""Tab completion for the interactive shell, where Python has the readline module.

Owner: Yohannes. completions() decides which words can finish a line and can be tested
anywhere; set_up_completion() connects it to readline. Windows has no readline module, so
there nothing happens: its console already keeps a history of the lines typed.
"""

import argparse

try:
    import readline
except ImportError:  # Windows
    readline = None

QUIT_WORDS = ("quit", "exit")
# Where a word sits in the line: the command, then its first argument.
COMMAND_POSITION = 1
ARGUMENT_POSITION = 2


def command_words(parser: argparse.ArgumentParser) -> dict[str, list[str]]:
    """Return every command with the words its first argument can take.

    For example {"add": ["new", "used", "collector"], "list": [], "report": ["valuation",
    "alerts", "ranking"], ...}. argparse has no public list of its subcommands, so this
    reads its actions: the subcommands action keeps the parser of each command in .choices.

    Args:
        parser: The parser of main.py.
    """
    words: dict[str, list[str]] = {}
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for name, command in action.choices.items():
                words[name] = first_choices(command)
    return words


def first_choices(parser: argparse.ArgumentParser) -> list[str]:
    """Return the choices of a command's first positional argument, or [] when it has none.

    Args:
        parser: The parser of one command, such as "report".
    """
    for action in parser._actions:
        if not action.option_strings and action.choices:
            return [str(name) for name in action.choices]
    return []


def completions(line: str, commands: dict[str, list[str]]) -> list[str]:
    """Return the words that can finish the last word of a line typed so far.

    The first word completes to a command, "help", "quit" or "exit"; the second to the first
    argument of that command, such as a kind after "add" or a command after "help".

    Args:
        line: The line up to the cursor.
        commands: What command_words() returns.
    """
    words = line.split()
    if not words or line.endswith(" "):
        words.append("")
    position = len(words)
    if position == COMMAND_POSITION:
        candidates = [*commands, "help", *QUIT_WORDS]
    elif position == ARGUMENT_POSITION and words[0] == "help":
        candidates = list(commands)
    elif position == ARGUMENT_POSITION:
        candidates = commands.get(words[0], [])
    else:
        candidates = []
    return [word for word in candidates if word.startswith(words[-1])]


def set_up_completion(commands: dict[str, list[str]]) -> None:
    """Turn on Tab completion and the arrow-key history of lines, where readline exists.

    Args:
        commands: What command_words() returns.
    """
    if readline is None:
        return

    def complete(_text: str, state: int) -> str | None:
        options = completions(readline.get_line_buffer()[: readline.get_endidx()], commands)
        return options[state] if state < len(options) else None

    readline.set_completer(complete)
    readline.set_completer_delims(" ")
    if "libedit" in (readline.__doc__ or ""):  # macOS ships libedit, which binds keys its own way
        readline.parse_and_bind("bind ^I rl_complete")
    else:
        readline.parse_and_bind("tab: complete")
