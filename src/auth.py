"""
Authentication module for session management
"""
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Optional
from src.logger import setup_logger

logger = setup_logger(__name__)

class AuthManager:
    def __init__(self):
        self._sessions: Dict[str, Dict] = {}  # session_id -> session_data
        self._session_timeout = timedelta(hours=24)  # 24 hour timeout
        
        # Default users (username: password_hash)
        # Password: admin123
        self._users = {
            "admin": self._hash_password("admin123"),
        }
    
    def _hash_password(self, password: str) -> str:
        """Hash password using SHA256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verify_password(self, username: str, password: str) -> bool:
        """Verify password for a user"""
        if username not in self._users:
            return False
        password_hash = self._hash_password(password)
        return secrets.compare_digest(password_hash, self._users[username])
    
    def create_session(self, username: str) -> str:
        """Create a new session for a user"""
        session_id = secrets.token_urlsafe(32)
        session_data = {
            "username": username,
            "created_at": datetime.now(),
            "last_accessed": datetime.now(),
            "ip_address": None,  # Will be set by middleware
        }
        self._sessions[session_id] = session_data
        logger.info(f"Session created for user: {username}")
        return session_id
    
    def validate_session(self, session_id: str) -> Optional[Dict]:
        """Validate a session and return user data if valid"""
        if not session_id or session_id not in self._sessions:
            return None
        
        session = self._sessions[session_id]
        
        # Check if session expired
        if datetime.now() - session["last_accessed"] > self._session_timeout:
            self.destroy_session(session_id)
            logger.info(f"Session expired and destroyed: {session_id[:8]}...")
            return None
        
        # Update last accessed
        session["last_accessed"] = datetime.now()
        return session
    
    def destroy_session(self, session_id: str):
        """Destroy a session (logout)"""
        if session_id in self._sessions:
            username = self._sessions[session_id]["username"]
            del self._sessions[session_id]
            logger.info(f"Session destroyed for user: {username}")
    
    def get_current_user(self, session_id: str) -> Optional[str]:
        """Get current username from session"""
        session = self.validate_session(session_id)
        return session["username"] if session else None
    
    def cleanup_expired_sessions(self):
        """Clean up expired sessions"""
        expired_sessions = []
        for session_id, session in self._sessions.items():
            if datetime.now() - session["last_accessed"] > self._session_timeout:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            self.destroy_session(session_id)
        
        if expired_sessions:
            logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")
    
    def get_session_count(self) -> int:
        """Get number of active sessions"""
        return len(self._sessions)

# Global auth manager instance
auth_manager = AuthManager()
