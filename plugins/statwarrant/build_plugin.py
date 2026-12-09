"""Package the StatWarrant plugin for a deployed HTTPS MCP endpoint."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile


def https_endpoint(value: str) -> str:
    try:
        url = urlsplit(value)
        if (
            url.scheme == "https"
            and url.hostname
            and url.username is None
            and url.password is None
            and url.path.endswith("/mcp")
            and not url.query
            and not url.fragment
            and not any(character.isspace() or ord(character) < 32 for character in value)
        ):
            return value
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("use an HTTPS MCP endpoint ending in /mcp")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("endpoint", type=https_endpoint, help="deployed Streamable HTTP MCP URL")
    parser.add_argument("--output", type=Path, default=Path("statwarrant-plugin.zip"))
    args = parser.parse_args()

    plugin = Path(__file__).resolve().parent
    config = json.loads((plugin / "mcp.json").read_text(encoding="utf-8"))
    config["mcpServers"]["statwarrant"] = {
        "type": "streamable-http",
        "url": args.endpoint,
        "extensions": {"com.openai": {"auth": {"type": "none"}}},
    }
    skill = "skills/check-statistical-claims/SKILL.md"
    with ZipFile(args.output, "x", compression=ZIP_DEFLATED) as archive:
        archive.write(plugin / "plugin.json", "plugin.json")
        archive.write(plugin / skill, skill)
        archive.writestr("mcp.json", json.dumps(config, indent=2) + "\n")
    print(args.output)


if __name__ == "__main__":
    main()
