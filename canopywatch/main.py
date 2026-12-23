"""Uvicorn entrypoint: python -m canopywatch.main"""

from __future__ import annotations

import uvicorn

from canopywatch.config import HOST, PORT


def main() -> None:
    uvicorn.run("canopywatch.api:app", host=HOST, port=PORT, reload=False)


if __name__ == "__main__":
    main()
