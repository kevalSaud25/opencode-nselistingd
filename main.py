from fastapi import FastAPI, HTTPException, Query, Request, Depends
from fastapi.responses import JSONResponse
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from datetime import datetime
from fastapi.middleware.cors import CORSMiddleware
from src.nse_client import NSEClient
from src.logger import setup_logger
from src.auth import auth_manager

logger = setup_logger(__name__)

app = FastAPI(
    title="NSE New Listings API",
    description="API to fetch new stock listings from National Stock Exchange of India",
    version="1.0.0"
)
origins = [
    "http://localhost:5173",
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

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    success: bool
    message: str
    username: Optional[str] = None

class UserResponse(BaseModel):
    authenticated: bool
    username: Optional[str] = None

# Session validation dependency
async def get_current_user(request: Request):
    """Validate session and return current user"""
    session_id = request.cookies.get("session_id")
    if not session_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    user = auth_manager.get_current_user(session_id)
    if not user:
        raise HTTPException(status_code=401, detail="Session expired or invalid")
    
    return user

@app.get("/", response_model=ListingSummary)
async def root(user: str = Depends(get_current_user)):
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
    limit: Optional[int] = Query(None, description="Limit number of results"),
    user: str = Depends(get_current_user)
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

# Authentication Endpoints
@app.post("/auth/login", response_model=LoginResponse)
async def login(request: Request, login_data: LoginRequest):
    """
    Authenticate user and create session
    """
    try:
        # Verify credentials
        if not auth_manager.verify_password(login_data.username, login_data.password):
            raise HTTPException(status_code=401, detail="Invalid username or password")
        
        # Create session
        session_id = auth_manager.create_session(login_data.username)
        
        # Create response with cookie
        response = JSONResponse({
            "success": True,
            "message": "Login successful",
            "username": login_data.username
        })
        
        # Set session cookie
        response.set_cookie(
            key="session_id",
            value=session_id,
            httponly=True,
            secure=False,  # Set to True in production with HTTPS
            samesite="lax",
            max_age=86400  # 24 hours
        )
        
        logger.info(f"User logged in: {login_data.username}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail="Login failed")

@app.post("/auth/logout")
async def logout(request: Request):
    """
    Logout user and destroy session
    """
    try:
        session_id = request.cookies.get("session_id")
        if session_id:
            auth_manager.destroy_session(session_id)
        
        response = JSONResponse({
            "success": True,
            "message": "Logout successful"
        })
        
        # Clear cookie
        response.delete_cookie(key="session_id")
        
        logger.info("User logged out")
        return response
        
    except Exception as e:
        logger.error(f"Logout error: {e}")
        raise HTTPException(status_code=500, detail="Logout failed")

@app.get("/auth/me", response_model=UserResponse)
async def get_current_user_info(user: str = Depends(get_current_user)):
    """
    Get current authenticated user info
    """
    return {
        "authenticated": True,
        "username": user
    }

@app.get("/auth/check")
async def check_auth(request: Request):
    """
    Check if user is authenticated (used by frontend)
    """
    session_id = request.cookies.get("session_id")
    user = auth_manager.get_current_user(session_id)
    
    if user:
        return {"authenticated": True, "username": user}
    else:
        raise HTTPException(status_code=401, detail="Not authenticated")

@app.get("/option-chain")
async def get_option_chain(
    symbol: str = Query(..., description="Trading symbol (e.g., NIFTY, BANKNIFTY, RELIANCE)"),
    instrument_type: str = Query(default="Indices", description="Type: Indices or Stocks"),
    expiry: Optional[str] = Query(None, description="Expiry date in DD-MMM-YYYY format (e.g., 17-Feb-2026)"),
    user: str = Depends(get_current_user)
):
    """
    Fetch option chain data for a given symbol
    
    - **symbol**: Trading symbol (e.g., NIFTY, BANKNIFTY, RELIANCE)
    - **instrument_type**: Type of instrument - "Indices" or "Stocks"
    - **expiry**: Optional expiry date filter (DD-MMM-YYYY format)
    """
    try:
        # Validate instrument type
        valid_types = ["Indices", "Stocks"]
        if instrument_type not in valid_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid instrument type. Must be one of: {', '.join(valid_types)}"
            )
        
        data = nse_client.get_option_chain(symbol, instrument_type, expiry)
        
        return {
            "success": True,
            "symbol": symbol,
            "instrument_type": instrument_type,
            "expiry": expiry,
            "data": data,
            "is_real_data": True
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching option chain: {e}")
        # Return 503 Service Unavailable to indicate temporary failure
        raise HTTPException(
            status_code=503,
            detail=str(e),
            headers={"Retry-After": "5"}
        )

@app.get("/option-chain/expiry-dates")
async def get_option_chain_expiry_dates(
    symbol: str = Query(..., description="Trading symbol (e.g., NIFTY, BANKNIFTY)"),
    instrument_type: str = Query(default="Indices", description="Type: Indices or Stocks"),
    user: str = Depends(get_current_user)
):
    """
    Get available expiry dates for option chain
    """
    try:
        data = nse_client.get_option_chain(symbol, instrument_type)
        expiry_dates = data.get("expiryDates", [])
        
        return {
            "success": True,
            "symbol": symbol,
            "expiry_dates": expiry_dates
        }
        
    except Exception as e:
        logger.error(f"Error fetching expiry dates: {e}")
        raise HTTPException(
            status_code=503,
            detail=str(e),
            headers={"Retry-After": "5"}
        )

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
