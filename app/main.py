from fastapi import FastAPI

from app.api.medication_requests import router as medication_requests_router
from app.errors import register_exception_handlers


def create_app() -> FastAPI:
    app = FastAPI(
        title="Medication Request Service",
        description="First version of a Medication Request API for clinical research staff.",
        version="0.1.0",
    )
    register_exception_handlers(app)
    app.include_router(medication_requests_router)
    return app


app = create_app()
