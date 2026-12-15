"""Entry point of the sentiment analysis REST service."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import __version__
from app.config import LOG_LEVEL, MODEL_CHECKSUM_PATH, MODEL_PATH
from app.model import SentimentModel
from app.schemas import ErrorResponse, HealthResponse, PredictionResponse, ReviewRequest

logging.basicConfig(
    level=LOG_LEVEL,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("sentiment-service")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # The model is loaded once, at startup. If the checksum does not match,
    # the service refuses to start: an explicit crash beats serving the wrong model.
    app.state.model = SentimentModel.load(MODEL_PATH, MODEL_CHECKSUM_PATH)
    yield
    app.state.model = None


app = FastAPI(
    title="Vetrinia Sentiment Analysis Service",
    description="Classifies English product reviews as positive, negative or neutral.",
    version=__version__,
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Turn Pydantic validation errors into short, readable messages."""
    details = []
    for err in exc.errors():
        parts = [str(p) for p in err.get("loc", []) if p != "body" and not isinstance(p, int)]
        field = ".".join(parts) or "body"
        message = err.get("msg", "invalid value").removeprefix("Value error, ")
        details.append(f"{field}: {message}")
    body = ErrorResponse(error="Invalid request", details=details)
    return JSONResponse(status_code=422, content=body.model_dump())


@app.post(
    "/predict",
    response_model=PredictionResponse,
    responses={422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Analyze the sentiment of a review",
)
def predict(payload: ReviewRequest, request: Request):
    model: SentimentModel = request.app.state.model
    try:
        sentiment, confidence = model.predict(payload.review)
    except Exception:
        logger.exception("Prediction failed")
        body = ErrorResponse(error="Internal error during prediction")
        return JSONResponse(status_code=500, content=body.model_dump())

    return PredictionResponse(sentiment=sentiment, confidence=round(confidence, 4))


@app.get("/health", response_model=HealthResponse, summary="Service health status")
def health(request: Request):
    loaded = getattr(request.app.state, "model", None) is not None
    return HealthResponse(status="ok" if loaded else "degraded", model_loaded=loaded)
