"""Keep provider mutations interactive and secret input separate from job options."""

import argparse
import getpass
import json
import sys
import warnings

from transcriber.cli.presentation import show_error
from transcriber.diagnostics.messages import EXIT_CANCELLED, EXIT_USAGE, ErrorMessage
from transcriber.errors import TranscriptionError
from transcriber.providers import vault

COMMAND = "providers"
TERMINAL_REQUIRED = ErrorMessage(
    "PRIVATE_INPUT_REQUIRED",
    "A private interactive terminal is required.",
    "Run this command in a terminal. Never put keys in arguments, pipes or chat.",
    EXIT_USAGE,
)


class ProviderParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse can otherwise echo accidental credential arguments.
        super().error(
            "Invalid provider command. See providers --help. Never pass a key as an argument."
        )


def parser(*, status_only):
    options = ProviderParser(prog=f"transcribe {COMMAND}", allow_abbrev=False)
    actions = ("status",) if status_only else ("status", "connect", "replace", "remove")
    options.add_argument("action", choices=actions)
    options.add_argument("provider", choices=tuple(vault.PROVIDERS))
    options.add_argument("--profile", default=vault.DEFAULT_PROFILE)
    options.add_argument("--json", action="store_true", help="Return redacted local status")
    return options


def private_input():
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            return getpass.getpass("API key (hidden): ")
        except (getpass.GetPassWarning, OSError):
            raise TranscriptionError(TERMINAL_REQUIRED) from None


def change(args):
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise TranscriptionError(TERMINAL_REQUIRED)
    saved = vault.status(args.provider, args.profile)["saved"]
    if args.action == "connect" and saved:
        raise TranscriptionError(vault.EXISTS)
    if args.action != "connect":
        if not saved:
            raise TranscriptionError(vault.MISSING)
        print(
            f"{args.action.capitalize()} the local {args.provider} key for {args.profile}? "
            "This does not revoke it at the provider. [y/N] ",
            end="",
            file=sys.stderr,
            flush=True,
        )
        if input().strip().lower() not in {"y", "yes"}:
            raise EOFError
    if args.action == "remove":
        vault.remove(args.provider, args.profile)
    else:
        vault.save(args.provider, args.profile, private_input(), replace=saved)


def run(argv, *, status_only=False):
    args = parser(status_only=status_only).parse_args(argv)
    structured = args.json or status_only
    try:
        if args.action != "status":
            change(args)
        result = vault.status(args.provider, args.profile)
    except TranscriptionError as exc:
        return show_error(exc.message, "json" if structured else "text")
    except (KeyboardInterrupt, EOFError):
        print("Cancelled. Check local status before retrying.", file=sys.stderr)
        return EXIT_CANCELLED
    if structured:
        print(json.dumps(result))
    else:
        label = "Key saved locally" if result["saved"] else "No key saved"
        print(
            f"{vault.PROVIDERS[args.provider]} ({args.profile}) — {label}. No provider contacted."
        )
    return 0
