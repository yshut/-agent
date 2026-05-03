"""Start the FastAPI web app on 127.0.0.1:8010."""

import uvicorn


if __name__ == "__main__":
    uvicorn.run("web:app", host="127.0.0.1", port=8010, log_level="info")
