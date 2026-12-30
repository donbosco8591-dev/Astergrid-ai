from dataset_engine import HeaderChoice
from xai_engine import explain_local_prediction
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from dataset_engine import (
    load_dataset,
    analyze_dataset,
    MAX_FILE_SIZE
)

from storage_engine import (
    save_dataset,
    get_dataset,
    get_dataset_metadata,
    list_datasets
)


app = FastAPI(
    title="Astergrid AI API",
    description="Intelligent Data Analytics Platform",
    version="2.0.0"
)


# Frontend connection
from rate_limit_engine import RateLimiter, identify_operation
from starlette.responses import JSONResponse

request_limiter = RateLimiter()


@app.middleware("http")
async def rate_limit_requests(request, call_next):

    operation = identify_operation(
        request.method,
        request.url.path
    )

    if operation is not None:

        allowed, retry_after = request_limiter.check(operation)

        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": (
                        "Too many requests. Please try again "
                        f"in {retry_after} seconds."
                    ),
                    "retry_after": retry_after
                },
                headers={
                    "Retry-After": str(retry_after),
                    "Cache-Control": "no-store"
                }
            )

    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)


# Home endpoint
from starlette.middleware.trustedhost import TrustedHostMiddleware

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=[
        "localhost",
        "127.0.0.1"
    ],
    www_redirect=False
)


@app.middleware("http")
async def api_security_headers(request, call_next):

    response = await call_next(request)

    if request.url.path.startswith("/api/"):

        headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-store",
            "Content-Security-Policy": (
                "default-src 'none'; "
                "frame-ancestors 'none'; "
                "base-uri 'none'; "
                "form-action 'none'"
            ),
            "Permissions-Policy": (
                "camera=(), microphone=(), geolocation=()"
            )
        }

        for name, value in headers.items():
            response.headers[name] = value

    return response


@app.get("/")
def home():
    return {
        "message": "Welcome to Astergrid AI API",
        "version": "2.0.0"
    }


# Backend health check
@app.get("/api/health")
def health_check():
    return {
        "status": "online",
        "service": "Astergrid AI Backend"
    }


# Upload, analyze and save dataset
from fastapi import Form
from dataset_engine import WorksheetChoice

@app.post("/api/dataset/upload")
def upload_dataset(
    file: UploadFile = File(...),
    sheet_name: str | None = Form(None),
    header_row: int | None = Form(None)
):

    try:

        content = file.file.read(MAX_FILE_SIZE + 1)

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File size exceeds the 50 MB limit."
            )

        filename = file.filename or ""

        try:
            df = load_dataset(
                content, filename,
                sheet_name=sheet_name,
                new_upload=True,
                header_row=header_row
            )
        except WorksheetChoice as choice:
            return {"status": "select_worksheet", "worksheets": choice.sheets}
        except HeaderChoice as choice:
            return {
                "status": "select_header",
                "sheet_name": choice.sheet,
                "recommendation": choice.recommendation,
                "preview": choice.preview
            }

        analysis = analyze_dataset(df)

        metadata = save_dataset(
            content, filename,
            sheet_name=df.attrs.get("astergrid_sheet"),
            header_row=df.attrs.get("astergrid_header_row"),
            formula_report=df.attrs.get("astergrid_formula_report"),
            blank_row_policy=df.attrs.get("astergrid_blank_row_policy"),
            blank_row_report=df.attrs.get("astergrid_blank_row_report"),
            identifier_policy=df.attrs.get("astergrid_identifier_policy"),
            identifier_report=df.attrs.get("astergrid_identifier_report")
        )

        return {
            "status": "success",
            "dataset_id": metadata["dataset_id"],
            "filename": filename,
            "file_size_bytes": len(content),
            "file_size_mb": round(
                len(content) / (1024 * 1024), 2
            ),
            "metadata": metadata,
            "analysis": analysis
        }

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to process the dataset."
        )

    finally:
        file.file.close()


# Retrieve saved dataset history
@app.get("/api/datasets")
def dataset_history():

    try:

        datasets = list_datasets()

        return {
            "status": "success",
            "total_datasets": len(datasets),
            "datasets": datasets
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve dataset history."
        )


# Retrieve and analyze a saved dataset
@app.get("/api/dataset/{dataset_id}")
def retrieve_dataset(dataset_id: str):

    try:

        metadata = get_dataset_metadata(dataset_id)

        df = get_dataset(dataset_id)

        analysis = analyze_dataset(df)

        return {
            "status": "success",
            "dataset_id": metadata["dataset_id"],
            "filename": metadata["filename"],
            "file_size_bytes": metadata["file_size_bytes"],
            "file_size_mb": round(
                metadata["file_size_bytes"] / (1024 * 1024), 2
            ),
            "metadata": metadata,
            "analysis": analysis
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve the dataset."
        )

        # ==========================================
# DATA CLEANING APIs
# ==========================================

from pydantic import BaseModel, Field
from fastapi.responses import Response

from cleaning_engine import (
    get_cleaning_recommendations,
    detect_outliers,
    clean_dataset
)


# Cleaning request configuration
class CleaningRequest(BaseModel):

    confirmed_markers: dict[str, list[str]] = Field(
        default_factory=dict
    )

    missing_methods: dict[str, str] = Field(
        default_factory=dict
    )

    remove_duplicates: bool = False

    outlier_columns: list[str] = Field(
        default_factory=list
    )


# Detect dataset cleaning requirements
@app.get("/api/dataset/{dataset_id}/cleaning")
def cleaning_information(dataset_id: str):

    try:

        df = get_dataset(dataset_id)

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "analysis": analyze_dataset(df),
            "recommendations": get_cleaning_recommendations(df),
            "outliers": detect_outliers(df)
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to inspect dataset."
        )


# Apply cleaning and save as a new dataset
@app.post("/api/dataset/{dataset_id}/clean")
def apply_cleaning(
    dataset_id: str,
    request: CleaningRequest
):

    try:

        df = get_dataset(dataset_id)

        metadata = get_dataset_metadata(dataset_id)

        from missing_value_engine import (
            detect_missing_markers,
            apply_confirmed_markers,
            normalize_marker
        )
        from dataset_engine import analyze_dataset

        marker_operations = []
        working_df = df

        if request.confirmed_markers:

            if not df.columns.is_unique:
                raise ValueError("Duplicate column names detected.")

            detected = detect_missing_markers(df)

            allowed = {
                (item["column"], item["marker"])
                for item in detected["markers"]
            }

            for column, markers in request.confirmed_markers.items():
                for marker in markers:
                    if (column, normalize_marker(marker)) not in allowed:
                        raise ValueError(
                            f"Unrecognized missing marker in {column}."
                        )

            working_df, marker_operations = apply_confirmed_markers(
                df,
                request.confirmed_markers
            )

        cleaned_df, report = clean_dataset(
            working_df,
            missing_methods=request.missing_methods,
            remove_duplicates=request.remove_duplicates,
            outlier_columns=request.outlier_columns
        )

        from pathlib import Path

        if marker_operations:

            report["before"] = analyze_dataset(df)

            report["operations"] = [
                {
                    "column": item["column"],
                    "operation": "confirmed_missing_marker_conversion",
                    "affected_values": item["converted_to_missing"],
                    "markers": item["markers"]
                }
                for item in marker_operations
            ] + report["operations"]

            report["quality_improvement"] = round(
                report["after"]["quality_score"]
                - report["before"]["quality_score"],
                2
            )

        original_name = Path(
            metadata["filename"]
        ).stem

        cleaned_filename = f"{original_name}_cleaned.csv"

        csv_content = cleaned_df.to_csv(
            index=False
        ).encode("utf-8")

        cleaned_metadata = save_dataset(
            csv_content,
            cleaned_filename
        )

        return {
            "status": "success",
            "original_dataset_id": dataset_id,
            "cleaned_dataset_id": cleaned_metadata["dataset_id"],
            "filename": cleaned_filename,
            "metadata": cleaned_metadata,
            "report": report
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to clean dataset."
        )


# Download dataset as CSV
@app.get("/api/dataset/{dataset_id}/download")
def download_dataset(dataset_id: str):

    try:

        df = get_dataset(dataset_id)

        csv_content = df.to_csv(
            index=False
        ).encode("utf-8-sig")

        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={
                "Content-Disposition":
                    'attachment; filename="dataset.csv"'
            }
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to download dataset."
        )

        # ==========================================
# ADVANCED DATA ANALYTICS API
# ==========================================

from analytics_engine import analyze_advanced


@app.get("/api/dataset/{dataset_id}/analytics")
def advanced_analytics(dataset_id: str):

    try:

        df = get_dataset(dataset_id)

        metadata = get_dataset_metadata(dataset_id)

        results = analyze_advanced(df)

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "filename": metadata["filename"],
            "analytics": results
        }

    except FileNotFoundError:

        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Unable to perform advanced analytics."
        )

# Scatter plot API
from scatter_engine import generate_scatter_data


@app.get("/api/dataset/{dataset_id}/scatter")
def scatter_plot(dataset_id: str, x_column: str, y_column: str):

    try:
        df = get_dataset(dataset_id)

        result = generate_scatter_data(
            df, x_column, y_column
        )

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "scatter": result
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate scatter plot."
        )


# Date-wise Trend Analysis API
from trend_engine import detect_date_columns, generate_trend_data


@app.get("/api/dataset/{dataset_id}/date-columns")
def dataset_date_columns(dataset_id: str):
    try:
        df = get_dataset(dataset_id)

        return {
            "status": "success",
            "date_columns": detect_date_columns(df)
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to detect date columns."
        )


@app.get("/api/dataset/{dataset_id}/trend")
def dataset_trend(
    dataset_id: str,
    date_column: str,
    value_column: str,
    frequency: str = "monthly",
    aggregation: str = "sum"
):
    try:
        df = get_dataset(dataset_id)

        result = generate_trend_data(
            df,
            date_column,
            value_column,
            frequency,
            aggregation
        )

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "trend": result
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate trend analysis."
        )


# Interactive Dataset Filtering API
from filter_engine import get_filter_options, apply_filters
from pydantic import BaseModel, Field


class DatasetFilterRequest(BaseModel):
    filters: list[dict] = Field(default_factory=list)


@app.get("/api/dataset/{dataset_id}/filter-options")
def dataset_filter_options(dataset_id: str):

    try:
        df = get_dataset(dataset_id)

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "options": get_filter_options(df)
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to load filter options."
        )


@app.post("/api/dataset/{dataset_id}/filtered-analytics")
def filtered_analytics(
    dataset_id: str,
    request: DatasetFilterRequest
):

    try:
        df = get_dataset(dataset_id)

        filtered = apply_filters(df, request.filters)

        analytics = (
            analyze_advanced(filtered)
            if not filtered.empty
            else None
        )

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "original_records": len(df),
            "filtered_records": len(filtered),
            "excluded_records": len(df) - len(filtered),
            "filters_applied": request.filters,
            "analytics": analytics
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to perform filtered analytics."
        )


# Filtered chart APIs

class FilteredScatterRequest(DatasetFilterRequest):
    x_column: str
    y_column: str


class FilteredTrendRequest(DatasetFilterRequest):
    date_column: str
    value_column: str
    frequency: str = "monthly"
    aggregation: str = "sum"


@app.post("/api/dataset/{dataset_id}/filtered-scatter")
def filtered_scatter(
    dataset_id: str,
    request: FilteredScatterRequest
):
    try:
        df = get_dataset(dataset_id)
        filtered = apply_filters(df, request.filters)

        result = (
            generate_scatter_data(
                filtered,
                request.x_column,
                request.y_column
            )
            if not filtered.empty
            else None
        )

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "original_records": len(df),
            "filtered_records": len(filtered),
            "scatter": result
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate filtered scatter plot."
        )


@app.post("/api/dataset/{dataset_id}/filtered-trend")
def filtered_trend(
    dataset_id: str,
    request: FilteredTrendRequest
):
    try:
        df = get_dataset(dataset_id)
        filtered = apply_filters(df, request.filters)

        result = (
            generate_trend_data(
                filtered,
                request.date_column,
                request.value_column,
                request.frequency,
                request.aggregation
            )
            if not filtered.empty
            else None
        )

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "original_records": len(df),
            "filtered_records": len(filtered),
            "trend": result
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate filtered trend."
        )


# ==========================================
# HYBRID AI ASSISTANT API
# ==========================================

import logging
from hybrid_ai_engine import analyze_question

ai_logger = logging.getLogger("datamind.ai")


class AIQuestionRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000
    )



from pydantic import BaseModel, Field, StrictStr
from column_meaning_engine import (
    load_column_meanings,
    save_column_meanings
)


class ColumnMeaningRequest(BaseModel):
    meanings: dict[StrictStr, StrictStr] = Field(
        max_length=100
    )


@app.get("/api/dataset/{dataset_id}/column-meanings")
def retrieve_column_meanings(dataset_id: str):

    try:
        df = get_dataset(dataset_id)
        meanings = load_column_meanings(
            dataset_id, df.columns
        )

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "meanings": meanings
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve column meanings."
        )


@app.post("/api/dataset/{dataset_id}/column-meanings")
def update_column_meanings(
    dataset_id: str,
    request: ColumnMeaningRequest
):

    try:
        df = get_dataset(dataset_id)

        meanings = save_column_meanings(
            dataset_id,
            request.meanings,
            df.columns
        )

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "meanings": meanings
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to save column meanings."
        )


@app.post("/api/dataset/{dataset_id}/ask")
def ask_dataset(
    dataset_id: str,
    request: AIQuestionRequest
):

    try:

        question = request.question.strip()

        if not question:
            raise ValueError(
                "Please enter a question."
            )

        df = get_dataset(dataset_id)
        metadata = get_dataset_metadata(dataset_id)

        column_meanings = load_column_meanings(
            dataset_id, df.columns
        )

        result = analyze_question(
            df, question,
            column_meanings=column_meanings
        )

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "filename": metadata["filename"],
            "answer": result
        }

    except FileNotFoundError:

        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        ai_logger.error('AI Assistant request failed.', exc_info=False)

        raise HTTPException(
            status_code=500,
            detail=(
                "AI Assistant is temporarily unavailable. "
                "Please try again."
            )
        )


from predictive_engine import (
    detect_problem_type,
    train_and_compare
)

from model_registry import (
    register_model,
    get_registered_model
)

from threading import Lock

from training_progress_engine import (
    TrainingProgress,
    TrainingCancelled
)

ml_training_lock = Lock()
ml_progress_lock = Lock()
ml_progress_jobs = {}


@app.get("/api/dataset/{dataset_id}/ml/progress")
def get_ml_training_progress(dataset_id: str):
    with ml_progress_lock:
        progress = ml_progress_jobs.get(dataset_id)

    if progress is None:
        return {
            "dataset_id": dataset_id,
            "status": "idle"
        }

    return progress.snapshot()



class MLInspectRequest(BaseModel):
    target: str



@app.post("/api/dataset/{dataset_id}/ml/cancel/{job_id}")
def cancel_ml_training(dataset_id: str, job_id: str):

    with ml_progress_lock:
        progress = ml_progress_jobs.get(dataset_id)

        if progress is None:
            raise HTTPException(
                status_code=404,
                detail="Training job not found."
            )

        state = progress.snapshot()

        if state["job_id"] != job_id:
            raise HTTPException(
                status_code=409,
                detail="Training job does not match."
            )

        if not progress.request_cancel():
            raise HTTPException(
                status_code=409,
                detail="Training has finished or entered final model saving."
            )

        return {
            "status": "cancellation_requested",
            "job_id": job_id,
            "message": "Stopping at the next safe checkpoint."
        }


class MLTrainRequest(BaseModel):
    job_id: str | None = None
    features: list[str]
    target: str
    problem_type: str
    group_column: str | None = None
    include_learning_curve: bool = False
    time_column: str | None = None
    enable_tuning: bool = False


@app.post("/api/dataset/{dataset_id}/ml/inspect")
def inspect_ml_dataset(
    dataset_id: str,
    request: MLInspectRequest
):
    try:
        df = get_dataset(dataset_id)

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "inspection": detect_problem_type(
                df, request.target
            )
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@app.post("/api/dataset/{dataset_id}/ml/train")
def train_ml_dataset(
    dataset_id: str,
    request: MLTrainRequest
):

    if not ml_training_lock.acquire(blocking=False):
        raise HTTPException(
            status_code=409,
            detail="Another model is currently training."
        )

    progress = None

    try:
        if request.job_id is not None:
            from uuid import UUID

            try:
                UUID(request.job_id)
            except (ValueError, AttributeError):
                raise ValueError("Invalid training job ID.")

        progress = TrainingProgress(
            dataset_id, request.job_id
        )

        with ml_progress_lock:
            ml_progress_jobs.clear()
            ml_progress_jobs[dataset_id] = progress
        df = get_dataset(dataset_id)

        if len(df) > 50000:
            raise ValueError(
                "ML training currently supports up to "
                "50,000 records."
            )

        if len(request.features) > 30:
            raise ValueError(
                "Select a maximum of 30 input features."
            )

        from threadpoolctl import threadpool_limits

        with threadpool_limits(limits=2):
            model, report = train_and_compare(
                df,
                request.features,
                request.target,
                request.problem_type,
                group_column=request.group_column,
                include_learning_curve=request.include_learning_curve,
                time_column=request.time_column,
                enable_tuning=request.enable_tuning,
                progress=progress
            )

        if not progress.begin_saving():
            raise TrainingCancelled()

        model_id = register_model(
            dataset_id, model, report
        )

        progress.update(stage="Training completed")
        progress.finish("completed")
        training_summary = progress.snapshot()

        return {
            "training_summary": training_summary,
            "status": "success",
            "dataset_id": dataset_id,
            "model_id": model_id,
            "report": report
        }

    except TrainingCancelled:
        if progress is not None:
            progress.finish("cancelled")

        raise HTTPException(
            status_code=409,
            detail="Training cancelled."
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        ai_logger.error('ML training failed.', exc_info=False)

        raise HTTPException(
            status_code=500,
            detail="Model training failed. Please try again."
        )

    finally:
        if progress is not None:
            progress.finish("failed")

        ml_training_lock.release()


import math
import pandas as pd
from pandas.api.types import is_numeric_dtype, is_bool_dtype


class MLPredictRequest(BaseModel):
    model_id: str
    values: dict


@app.post("/api/dataset/{dataset_id}/ml/predict")
def predict_ml_dataset(
    dataset_id: str,
    request: MLPredictRequest
):

    try:
        entry = get_registered_model(
            dataset_id, request.model_id
        )

        model = entry["model"]
        report = entry["report"]

        features = report["features"]
        values = request.values

        if set(values) != set(features):
            raise ValueError(
                "Provide exactly the required input features."
            )

        df = get_dataset(dataset_id)
        prepared = {}
        warnings = []

        for col in features:

            value = values[col]

            if is_numeric_dtype(df[col]) and not is_bool_dtype(df[col]):

                if isinstance(value, bool):
                    raise ValueError(
                        f"'{col}' requires a numerical value."
                    )

                try:
                    value = float(value)
                except (TypeError, ValueError):
                    raise ValueError(
                        f"'{col}' requires a numerical value."
                    )

                if not math.isfinite(value):
                    raise ValueError(
                        f"Invalid numerical value for '{col}'."
                    )

                schema = report["input_schema"][col]

                minimum = schema["minimum"]
                maximum = schema["maximum"]

                if minimum is not None and maximum is not None and (
                    value < minimum or value > maximum
                ):
                    warnings.append(
                        f"'{col}' is outside the observed "
                        "training range. Prediction may be unreliable."
                    )

            else:

                if value is None or not isinstance(
                    value, (str, bool, int, float)
                ):
                    raise ValueError(
                        f"Invalid category for '{col}'."
                    )

                value = str(value)

                categories = set(
                    report["input_schema"][col]["options"]
                )

                if value not in categories:
                    warnings.append(
                        f"Unseen category for '{col}'. "
                        "Prediction may be unreliable."
                    )

            prepared[col] = value

        input_data = pd.DataFrame(
            [prepared], columns=features
        )

        prediction = model.predict(input_data)[0]

        if report["problem_type"] == "regression":

            prediction = float(prediction)

            if not math.isfinite(prediction):
                raise ValueError("Invalid prediction generated.")

        else:
            prediction = str(prediction)

        try:
            explanation = explain_local_prediction(
                model,
                input_data,
                report
            )

            if not math.isfinite(explanation["original_score"]):
                raise ValueError("Invalid explanation score.")

            if any(
                not math.isfinite(item["effect"])
                for item in explanation["feature_effects"]
            ):
                raise ValueError("Invalid feature effect.")

        except Exception:
            ai_logger.error('Local XAI calculation failed.', exc_info=False)

            explanation = {
                "status": "unavailable",
                "note": "Individual explanation could not be generated."
            }

        if not report["beats_baseline"]:
            warnings.append(
                "Model did not outperform the validation baseline."
            )

        return {
            "status": "success",
            "dataset_id": dataset_id,
            "model_id": request.model_id,
            "model": report["best_model"],
            "target": report["target"],
            "problem_type": report["problem_type"],
            "prediction": prediction,
            "warnings": warnings,
            "explanation": explanation
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        ai_logger.error('ML prediction failed.', exc_info=False)

        raise HTTPException(
            status_code=500,
            detail="Unable to generate prediction."
        )


# DATAMIND AUTOMATIC INSIGHTS API
@app.get("/api/dataset/{dataset_id}/insights")
def dataset_insights(dataset_id: str):
    import logging
    from fastapi import HTTPException
    from storage_engine import get_dataset
    from insights_engine import generate_insights

    try:
        df = get_dataset(dataset_id)

        if df is None:
            raise HTTPException(
                status_code=404,
                detail="Dataset not found."
            )

        return {
            "dataset_id": dataset_id,
            **generate_insights(df)
        }

    except HTTPException:
        raise

    except (FileNotFoundError, KeyError):
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    except Exception:
        logging.getLogger(__name__).error('Insights generation failed', exc_info=False)
        raise HTTPException(
            status_code=500,
            detail="Unable to generate dataset insights."
        )


# DataMind AI - PDF summary for the selected saved dataset
from fastapi.responses import Response

@app.get("/api/dataset/{dataset_id}/report.pdf", response_class=Response)
def download_datamind_report(dataset_id: str, model_id: str | None = None):
    from datamind_pdf import make_pdf
    from insights_engine import generate_insights
    from storage_engine import get_dataset, get_dataset_metadata
    import logging

    try:
        meta = get_dataset_metadata(dataset_id)
        df = get_dataset(dataset_id)
        if df is None or not meta:
            raise FileNotFoundError()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Dataset not found.")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid dataset.")
    if df.empty:
        raise HTTPException(status_code=422, detail="No records to report.")
    ml = None
    if model_id:
        from model_registry import get_registered_model
        try:
            entry = get_registered_model(dataset_id, model_id)
            if not entry or str(entry.get("dataset_id",dataset_id)) != str(dataset_id):
                raise ValueError()
            ml = entry.get("report")
            if not isinstance(ml,dict) or not ml.get("test_metrics"):
                raise ValueError()
        except (KeyError, ValueError, FileNotFoundError, HTTPException):
            raise HTTPException(status_code=409, detail="Re-train this model or download the dataset report without ML results.")
    try:
        output = make_pdf(df, meta.get("filename") or "Selected dataset", generate_insights(df), ml=ml)
    except Exception:
        logging.getLogger(__name__).error('PDF report failed', exc_info=False)
        raise HTTPException(status_code=500, detail="Could not create the PDF report.")
    return Response(content=output, media_type="application/pdf", headers={
        "Content-Disposition": 'attachment; filename="Astergrid_Report.pdf"',
        "Cache-Control": "no-store"
    })


# DataMind AI - model history scoped to the saved dataset
@app.get("/api/dataset/{dataset_id}/ml/saved")
def datamind_saved_models(dataset_id: str):
    from model_registry import list_registered_models
    from storage_engine import get_dataset_metadata
    try:
        if not get_dataset_metadata(dataset_id):
            raise FileNotFoundError()
        return {"dataset_id":dataset_id,"models":list_registered_models(dataset_id)}
    except FileNotFoundError:
        raise HTTPException(status_code=404,detail="Dataset not found.")
    except ValueError as exc:
        raise HTTPException(status_code=400,detail=str(exc)) from exc


@app.get("/api/dataset/{dataset_id}/ml/saved/{model_id}")
def datamind_load_model(dataset_id: str, model_id: str):
    from model_registry import get_registered_model
    from storage_engine import get_dataset_metadata
    from fastapi.responses import JSONResponse
    from fastapi.encoders import jsonable_encoder
    try:
        if not get_dataset_metadata(dataset_id):
            raise FileNotFoundError()
        entry=get_registered_model(dataset_id,model_id)
        response={"status":"success","dataset_id":dataset_id,"model_id":model_id,
                  "created_at":entry["created_at"],"report":entry["report"]}
        return JSONResponse(jsonable_encoder(response),headers={"Cache-Control":"no-store"})
    except FileNotFoundError:
        raise HTTPException(status_code=404,detail="Dataset not found.")
    except ValueError as exc:
        raise HTTPException(status_code=400,detail=str(exc)) from exc
