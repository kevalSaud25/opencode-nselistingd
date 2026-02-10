from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from datetime import datetime
from fastapi.middleware.cors import CORSMiddleware
from src.nse_client import NSEClient
from src.logger import setup_logger

logger = setup_logger(__name__)

app = FastAPI(
    title="NSE New Listings API",
    description="API to fetch new stock listings from National Stock Exchange of India",
    version="1.0.0"
)
origins = [
    "http://localhost:5174",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # Allows the specified origins
    allow_credentials=True, # Allows cookies to be included in cross-origin requests
    allow_methods=["*"],    # Allows all methods (GET, POST, PUT, DELETE, etc)
    allow_headers=["*"],    # Allows all headers
)

# Initialize NSE client
nse_client = NSEClient()

# Pydantic models
class ListingSummary(BaseModel):
    available_types: List[str]
    counts: Dict[str, int]
    last_updated: Optional[str]
    endpoints: Dict[str, str]

class ListingItem(BaseModel):
    data: List[Dict[str, Any]]
    count: int
    type: Optional[str] = None
    filters_applied: Optional[Dict] = None

class ErrorResponse(BaseModel):
    detail: str

@app.get("/", response_model=ListingSummary)
async def root():
    """
    Root endpoint showing available listing types, counts, and API information
    """
    try:
        summary = nse_client.get_summary()
        return summary
    except Exception as e:
        logger.error(f"Error getting summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/listings/{listing_type}", response_model=ListingItem)
async def get_listings_by_type(
    listing_type: str,
    limit: Optional[int] = Query(None, description="Limit number of results")
):
    """
    Get listings by type (ACTIVE, FORTHCOMING, or RECENT)
    
    - **listing_type**: Type of listing (ACTIVE, FORTHCOMING, RECENT)
    - **limit**: Optional limit on number of results
    """
    try:
        # Validate listing type
        valid_types = ["ACTIVE", "FORTHCOMING", "RECENT"]
        if listing_type.upper() not in valid_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid listing type. Must be one of: {', '.join(valid_types)}"
            )
        
        data = nse_client.get_listings_by_type(listing_type.upper())
        
        if limit and limit > 0:
            data = data[:limit]
        
        return {
            "data": data,
            "count": len(data),
            "type": listing_type.upper(),
            "filters_applied": {"limit": limit} if limit else {}
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching listings by type: {e}")
        raise HTTPException(status_code=500, detail=str(e))





@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
