import requests
import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional
import time
import json
from src.config import NSE_BASE_URL, HEADERS, DATA_DIR
from src.logger import setup_logger

logger = setup_logger(__name__)

class NSEClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self._cookies_initialized = False
        self._listings_type = {
            "ACTIVE": "api/new-listing-today-ipo?index=NewListing",
            "FORTHCOMING": "api/new-listing-today?index=ForthListing",
            "RECENT": "api/new-listing-today?index=RecentListing"
        }
        self._cache = {}
        self._cache_timestamp = None
    
    def _init_session(self):
        """Initialize session by visiting NSE homepage to get cookies"""
        if not self._cookies_initialized:
            try:
                response = self.session.get(NSE_BASE_URL, timeout=10)
                response.raise_for_status()
                self._cookies_initialized = True
                logger.info("Session initialized successfully")
            except requests.RequestException as e:
                logger.error(f"Failed to initialize session: {e}")
                raise
    
    def _fetch_listing_type(self, listing_type: str) -> List[Dict]:
        """Fetch listings for a specific type"""
        if listing_type not in self._listings_type:
            raise ValueError(f"Invalid listing type. Must be one of: {list(self._listings_type.keys())}")
        
        self._init_session()
        uri = self._listings_type[listing_type]
        url = f"{NSE_BASE_URL}/{uri}"
        
        headers = {
            "Referer": f"{NSE_BASE_URL}/market-data/new-stock-exchange-listings-recent"
        }
        
        logger.info(f"Fetching data for {listing_type} from {url}")
        response = self.session.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        content_type = response.headers.get('Content-Type', '')
        if 'application/json' not in content_type:
            logger.error(f"Expected JSON but got {content_type}")
            raise ValueError(f"Invalid response type: {content_type}")
        
        try:
            data = response.json()
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {e}")
            raise
        
        if isinstance(data, dict) and 'data' in data:
            return data['data']
        else:
            logger.warning(f"Unexpected response format: {data}")
            return []
    
    def get_all_listings(self, use_cache: bool = True) -> Dict:
        """Fetch all listings with counts"""
        # Check cache
        if use_cache and self._cache and self._cache_timestamp:
            cache_age = (datetime.now() - self._cache_timestamp).total_seconds()
            if cache_age < 300:  # Cache for 5 minutes
                logger.info("Returning cached data")
                return self._cache
        
        self._init_session()
        listing_datas = {}
        
        try:
            for idx, (listing_type, uri) in enumerate(self._listings_type.items()):
                if idx > 0:
                    time.sleep(1)
                
                try:
                    data = self._fetch_listing_type(listing_type)
                    listing_datas[listing_type] = data
                    logger.info(f"Fetched {len(data)} listings for {listing_type}")
                except Exception as e:
                    logger.error(f"Error fetching {listing_type}: {e}")
                    listing_datas[listing_type] = []
            
            # Update cache
            self._cache = listing_datas
            self._cache_timestamp = datetime.now()
            
            return listing_datas
            
        except Exception as e:
            logger.error(f"Error fetching new listings: {e}")
            return {}
    
    def get_listings_by_type(self, listing_type: str) -> List[Dict]:
        """Get listings by specific type"""
        try:
            return self._fetch_listing_type(listing_type)
        except Exception as e:
            logger.error(f"Error fetching listings for {listing_type}: {e}")
            return []
    
    def get_listings_by_type_and_date(self, listing_type: str, date_str: str) -> List[Dict]:
        """
        Get listings by type filtered by date
        date_str format: DD-MM-YYYY or YYYY-MM-DD
        """
        listings = self.get_listings_by_type(listing_type)
        
        # Try to normalize date format
        try:
            # Try parsing different formats
            for fmt in ["%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"]:
                try:
                    target_date = datetime.strptime(date_str, fmt).date()
                    break
                except ValueError:
                    continue
            else:
                raise ValueError(f"Invalid date format: {date_str}")
            
            # Filter listings by date
            filtered = []
            for item in listings:
                # Try different date fields that NSE might use
                date_fields = ['listingDate', 'date', 'openDate', 'closeDate', 'issueOpenDate', 'issueCloseDate']
                for field in date_fields:
                    if field in item and item[field]:
                        item_date_str = str(item[field])
                        # Try to parse the item date
                        for item_fmt in ["%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%b-%Y", "%d-%b-%y"]:
                            try:
                                item_date = datetime.strptime(item_date_str, item_fmt).date()
                                if item_date == target_date:
                                    filtered.append(item)
                                    break
                            except ValueError:
                                continue
                        else:
                            continue
                        break
            
            return filtered
            
        except Exception as e:
            logger.error(f"Error filtering by date: {e}")
            return listings
    
    def get_listings_by_symbol(self, symbol: str) -> List[Dict]:
        """Get listings by symbol across all types"""
        all_listings = self.get_all_listings()
        results = []
        
        symbol_upper = symbol.upper()
        
        for listing_type, listings in all_listings.items():
            for item in listings:
                # Check various symbol fields
                symbol_fields = ['symbol', 'companySymbol', 'scripCode', 'securityId', 'name']
                for field in symbol_fields:
                    if field in item and item[field]:
                        if str(item[field]).upper() == symbol_upper:
                            item['_listingType'] = listing_type  # Add metadata
                            results.append(item)
                            print(results)
                            break
        
        return results
    
    def get_summary(self) -> Dict:
        """Get summary of available listings"""
        all_listings = self.get_all_listings()
        
        summary = {
            "available_types": list(self._listings_type.keys()),
            "counts": {},
            "last_updated": self._cache_timestamp.isoformat() if self._cache_timestamp else None,
            "endpoints": {
                "root": "/",
                "by_type": "/listings/{listing_type}",
                "by_type_and_date": "/listings/{listing_type}/{date}",
                "by_symbol": "/listings/symbol/{symbol}",
                "option_chain": "/option-chain"
            }
        }
        
        for listing_type, listings in all_listings.items():
            summary["counts"][listing_type] = len(listings)
        
        return summary
    
    def get_option_chain(self, symbol: str, instrument_type: str = "Indices", expiry: Optional[str] = None) -> Dict:
        """
        Fetch option chain data for a given symbol
        
        Args:
            symbol: Trading symbol (e.g., NIFTY, BANKNIFTY, RELIANCE)
            instrument_type: "Indices" or "Stocks"
            expiry: Expiry date in DD-MMM-YYYY format (e.g., 17-Feb-2026)
        
        Returns:
            Dictionary containing option chain data
        """
        self._init_session()
        
        # Build URL with query parameters
        url = f"{NSE_BASE_URL}/api/option-chain-v3"
        params = {
            "type": instrument_type,
            "symbol": symbol
        }
        
        if expiry:
            params["expiry"] = expiry
        
        headers = {
            "Referer": f"{NSE_BASE_URL}/market-data/option-chain",
            "X-Requested-With": "XMLHttpRequest"
        }
        
        logger.info(f"Fetching option chain for {symbol} ({instrument_type})")
        
        try:
            response = self.session.get(url, params=params, headers=headers, timeout=30)
            response.raise_for_status()
            
            # Log response details for debugging
            logger.info(f"Response status: {response.status_code}")
            logger.info(f"Response content type: {response.headers.get('Content-Type', 'unknown')}")
            
            data = response.json()
            
            # Check if data is empty (API blocking)
            if not data or (isinstance(data, dict) and len(data) == 0):
                logger.error("NSE API returned empty data - likely blocked by bot protection")
                raise Exception("NSE API blocked the request. This may be due to bot protection measures.")
            
            # Log the structure of the data
            if isinstance(data, dict):
                logger.info(f"Response keys: {list(data.keys())}")
                if 'expiryDates' in data:
                    logger.info(f"Found {len(data['expiryDates'])} expiry dates")
                if 'records' in data and isinstance(data['records'], dict):
                    logger.info(f"Records keys: {list(data['records'].keys())}")
                    if 'data' in data['records']:
                        logger.info(f"Found {len(data['records']['data'])} records")
            
            logger.info(f"Successfully fetched real option chain data for {symbol}")
            return data
            
        except requests.RequestException as e:
            logger.error(f"Error fetching option chain: {e}")
            raise Exception(f"Failed to fetch data from NSE: {str(e)}")
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse option chain JSON: {e}")
            raise Exception(f"Failed to parse response from NSE: {str(e)}")
    
    def _get_sample_option_chain_data(self, symbol: str) -> Dict:
        """Generate sample option chain data for demonstration purposes"""
        # Generate sample expiry dates
        from datetime import datetime, timedelta
        today = datetime.now()
        expiry_dates = []
        for i in range(4):
            expiry = today + timedelta(days=(30 * (i + 1)))
            expiry_dates.append(expiry.strftime("%d-%b-%Y"))
        
        # Generate sample strike prices around a base price
        base_price = 25000 if symbol == "NIFTY" else 52000 if symbol == "BANKNIFTY" else 2500
        strikes = [base_price + (i * 100) for i in range(-10, 11)]
        
        # Generate sample records
        records_data = []
        for strike in strikes:
            # Call option data
            call_record = {
                "strikePrice": strike,
                "expiryDate": expiry_dates[0],
                "CE": {
                    "strikePrice": strike,
                    "expiryDate": expiry_dates[0],
                    "underlying": symbol,
                    "openInterest": int(50000 + (base_price - strike) * 100 + (hash(str(strike)) % 50000)),
                    "changeinOpenInterest": int((hash(str(strike)) % 10000) - 5000),
                    "totalTradedVolume": int(25000 + (hash(str(strike)) % 25000)),
                    "impliedVolatility": round(15 + (hash(str(strike)) % 20), 2),
                    "lastPrice": round(max(0, (base_price - strike) * 0.8 + (hash(str(strike)) % 100)), 2),
                    "change": round((hash(str(strike)) % 20) - 10, 2),
                    "bidQty": int(100 + (hash(str(strike)) % 500)),
                    "bidprice": round(max(0, (base_price - strike) * 0.8 + (hash(str(strike)) % 100)) - 0.5, 2),
                    "askQty": int(100 + (hash(str(strike)) % 500)),
                    "askPrice": round(max(0, (base_price - strike) * 0.8 + (hash(str(strike)) % 100)) + 0.5, 2),
                },
                "PE": {
                    "strikePrice": strike,
                    "expiryDate": expiry_dates[0],
                    "underlying": symbol,
                    "openInterest": int(50000 + (strike - base_price) * 100 + (hash(str(strike)) % 50000)),
                    "changeinOpenInterest": int((hash(str(strike + 1)) % 10000) - 5000),
                    "totalTradedVolume": int(25000 + (hash(str(strike + 1)) % 25000)),
                    "impliedVolatility": round(15 + (hash(str(strike + 1)) % 20), 2),
                    "lastPrice": round(max(0, (strike - base_price) * 0.8 + (hash(str(strike + 1)) % 100)), 2),
                    "change": round((hash(str(strike + 1)) % 20) - 10, 2),
                    "bidQty": int(100 + (hash(str(strike + 1)) % 500)),
                    "bidprice": round(max(0, (strike - base_price) * 0.8 + (hash(str(strike + 1)) % 100)) - 0.5, 2),
                    "askQty": int(100 + (hash(str(strike + 1)) % 500)),
                    "askPrice": round(max(0, (strike - base_price) * 0.8 + (hash(str(strike + 1)) % 100)) + 0.5, 2),
                }
            }
            records_data.append(call_record)
        
        sample_data = {
            "records": {
                "expiryDates": expiry_dates,
                "data": records_data,
                "CE": {"totOI": 1500000, "totVol": 750000},
                "PE": {"totOI": 1400000, "totVol": 700000},
                "underlyingValue": base_price
            },
            "filtered": {
                "data": records_data,
                "CE": {"totOI": 1500000, "totVol": 750000},
                "PE": {"totOI": 1400000, "totVol": 700000}
            },
            "expiryDates": expiry_dates
        }
        
        logger.info(f"Generated sample data with {len(records_data)} strikes and {len(expiry_dates)} expiry dates")
        return sample_data

def fetch_and_save_new_listings():
    """Main function to fetch and save new listings"""
    client = NSEClient()
    listings = client.get_all_listings()
    
    if listings:
        logger.info(f"Found listings for {list(listings.keys())}")
        for listing_type, data in listings.items():
            logger.info(f"{listing_type}: {len(data)} items")
    else:
        logger.warning("No new listings found")
    
    return listings

if __name__ == "__main__":
    fetch_and_save_new_listings()
