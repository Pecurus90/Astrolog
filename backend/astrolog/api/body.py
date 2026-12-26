"""A streamed request body, read up to its cap: never the whole of one too large."""

from fastapi import HTTPException, Request


async def read_capped(request: Request, limit: int) -> bytes:
    """The body itself; 413 `too_large` past `limit` bytes."""
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > limit:
            raise HTTPException(status_code=413, detail={"code": "too_large"})
    return bytes(raw)
