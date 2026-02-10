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
                "by_symbol": "/listings/symbol/{symbol}"
            }
        }
        
        for listing_type, listings in all_listings.items():
            summary["counts"][listing_type] = len(listings)
        
        return summary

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
