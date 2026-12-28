"""A file the page keeps: its ETag, and a 304 while the page already has it."""

from collections.abc import Callable

from fastapi import Request, Response

# Asked again at every use: the answer is a 304 while nothing changed.
_KEPT = {"Cache-Control": "private, no-cache", "X-Content-Type-Options": "nosniff"}
# The file's tag, and the one the page says it has. [C RFC 9110 8.8.3, 13.1.2]
_TAG, _HAS = "ETag", "If-None-Match"


def answer(request: Request, digest: str, content_type: str, read: Callable[[], bytes]) -> Response:
    """The file with its digest as ETag: asked again at every use, read and sent only when the
    page does not have it."""
    tag = f'"{digest}"'
    headers = {_TAG: tag, **_KEPT}
    # a proxy that compresses marks the tag as weak, "W/"
    if request.headers.get(_HAS) in (tag, f"W/{tag}"):
        return Response(status_code=304, headers=headers)
    return Response(read(), media_type=content_type, headers=headers)
