from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="Mini Parcel & Status Tracker API", version="1.0.0")

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
