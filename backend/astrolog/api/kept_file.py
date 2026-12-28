"""A file the page keeps: its ETag, and a 304 while the page already has it."""

from collections.abc import Callable

from fastapi import Request, Response


def answer(request: Request, digest: str, content_type: str, read: Callable[[], bytes]) -> Response:
    """The file with its digest as ETag: asked again at every use, read and sent only when the
    page does not have it."""
    tag = f'"{digest}"'
    headers = {
        "ETag": tag,
        "Cache-Control": "private, no-cache",
        "X-Content-Type-Options": "nosniff",
    }
    # a proxy that compresses marks the tag as weak, "W/"
    if request.headers.get("if-none-match", "").removeprefix("W/") == tag:
        return Response(status_code=304, headers=headers)
    return Response(read(), media_type=content_type, headers=headers)
