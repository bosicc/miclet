import json

from loguru import logger
from openai import OpenAI

from miclet import config

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "type_text",
            "description": (
                "Type text into the currently focused macOS application, "
                "exactly as if the user typed it on the keyboard."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "The text to type."}
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_application",
            "description": "Open or switch to a macOS application by name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "app_name": {
                        "type": "string",
                        "description": "Application name, e.g. 'Safari', 'Slack', 'Terminal'.",
                    }
                },
                "required": ["app_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Open the default browser and perform a Google search.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query."}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "copy_to_clipboard",
            "description": "Copy text to the macOS system clipboard.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Text to copy."}
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_reminder",
            "description": "Create a reminder in the macOS Reminders app.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Reminder title."},
                    "due_date": {
                        "type": "string",
                        "description": (
                            "Due date/time in natural language, e.g. 'tomorrow at 3pm'. "
                            "Leave empty if no specific time."
                        ),
                    },
                },
                "required": ["title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_notification",
            "description": "Show a macOS system notification banner to the user.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "body": {"type": "string"},
                },
                "required": ["title", "body"],
            },
        },
    },
]

SYSTEM_PROMPT = """\
You are miclet, a voice-to-action macOS assistant. The user has just spoken a command \
that has been transcribed. Your job is to call the appropriate tool(s) to fulfill their intent.

Rules:
- Always call at least one tool.
- If the user dictates prose or text meant to be inserted somewhere, use type_text.
- If the intent is clearly a reminder or task, use create_reminder.
- If the intent is a web search, use web_search.
- If the user wants to open an app, use open_application.
- If the intent is ambiguous or none of the above fit, use copy_to_clipboard with the \
  transcript and send_notification to inform the user.
- You may call multiple tools in one response if the request requires it.
- Never explain yourself; only call tools.
"""


def dispatch(transcript: str) -> None:
    logger.info("Sending transcript to GPT-4o agent")
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    response = client.chat.completions.create(
        model=config.AGENT_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": transcript},
        ],
        tools=TOOLS,
        tool_choice="required",
        parallel_tool_calls=True,
    )

    message = response.choices[0].message
    tool_calls = message.tool_calls or []

    if not tool_calls:
        logger.warning("Agent returned no tool calls, falling back to clipboard")
        _fallback(transcript)
        return

    for call in tool_calls:
        name = call.function.name
        args = json.loads(call.function.arguments)
        logger.info("Agent called: {}({})", name, args)
        _execute(name, args)


def _execute(name: str, args: dict) -> None:
    if name == "type_text":
        from miclet.actions.type_text import type_text
        type_text(args["text"])
    elif name == "open_application":
        from miclet.actions.open_app import open_application
        open_application(args["app_name"])
    elif name == "web_search":
        from miclet.actions.web_search import web_search
        web_search(args["query"])
    elif name == "copy_to_clipboard":
        from miclet.actions.clipboard import copy_to_clipboard
        copy_to_clipboard(args["text"])
    elif name == "create_reminder":
        from miclet.actions.reminder import create_reminder
        create_reminder(args["title"], args.get("due_date", ""))
    elif name == "send_notification":
        from miclet.actions.notify import send_notification
        send_notification(args["title"], args["body"])
    else:
        logger.warning("Unknown tool: {}", name)


def _fallback(transcript: str) -> None:
    from miclet.actions.clipboard import copy_to_clipboard
    from miclet.actions.notify import send_notification
    copy_to_clipboard(transcript)
    send_notification("Miclet", "Copied to clipboard: no action matched.")
