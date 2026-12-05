"""Persist user suggestions and problem reports to text files."""

from typing import Literal

import anyio

from crtm_bot.settings import PathsConfig


async def store_feedback(
    kind: Literal["suggest", "report"],
    text: str,
    paths_config: PathsConfig,
) -> None:
    """Append a user feedback entry to its target file.

    Suggestions go to the suggestions file and reports go to the reports
    file, both resolved from the paths configuration. The parent folder of
    the target file is created when missing.

    Args:
        kind: Feedback category, either 'suggest' or 'report'.
        text: Feedback message written by the user.
        paths_config: Paths configuration holding the target file paths.

    Raises:
        OSError: If the target file or its folder cannot be written.
    """
    path = (
        paths_config.suggestions_file
        if kind == "suggest"
        else paths_config.reports_file
    )
    await anyio.Path(path.parent).mkdir(parents=True, exist_ok=True)
    async with await anyio.open_file(
        path,
        mode="a",
        encoding="utf-8",
    ) as f:
        _ = await f.write(f"{text}\n\n")
