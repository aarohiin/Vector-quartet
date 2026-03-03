"""
Utility functions for Bharat Sewa Assistant
"""

import re
import uuid
import hashlib
from typing import Dict, Any, List, Optional


def validate_request(body: Dict, required_fields: List[str]) -> bool:
    """
    Validate that required fields are present in request body.
    
    Args:
        body: Request body dictionary
        required_fields: List of required field names
        
    Returns:
        True if all required fields present
        
    Raises:
        ValueError: If required fields are missing
    """
    missing = [field for field in required_fields if field not in body]
    if missing:
        raise ValueError(f"Missing required fields: {', '.join(missing)}")
    return True


def generate_id(prefix: str = '') -> str:
    """
    Generate a unique ID with optional prefix.
    
    Args:
        prefix: Optional prefix for the ID
        
    Returns:
        Unique ID string
    """
    unique_id = uuid.uuid4().hex[:12]
    return f"{prefix}{unique_id}" if prefix else unique_id


def mask_pii(text: str, pii_patterns: Optional[Dict] = None) -> str:
    """
    Mask personally identifiable information in text.
    
    Args:
        text: Input text
        pii_patterns: Custom PII patterns to mask
        
    Returns:
        Text with PII masked
    """
    default_patterns = {
        'phone': (r'\b\d{10}\b', '**********'),
        'aadhaar': (r'\b\d{4}\s?\d{4}\s?\d{4}\b', 'XXXX XXXX XXXX'),
        'email': (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '***@***.com'),
    }
    
    patterns = pii_patterns or default_patterns
    masked_text = text
    
    for pattern_name, (pattern, replacement) in patterns.items():
        masked_text = re.sub(pattern, replacement, masked_text)
    
    return masked_text


def hash_identifier(identifier: str, salt: Optional[str] = None) -> str:
    """
    Hash an identifier for privacy.
    
    Args:
        identifier: String to hash
        salt: Optional salt
        
    Returns:
        Hashed string
    """
    text = f"{identifier}{salt or ''}"
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def normalize_text(text: str, language: str = 'hi') -> str:
    """
    Normalize text for processing.
    
    Args:
        text: Input text
        language: Language code
        
    Returns:
        Normalized text
    """
    # Remove extra whitespace
    text = ' '.join(text.split())
    
    # Normalize punctuation
    text = re.sub(r'[\n\r\t]+', ' ', text)
    
    if language == 'hi':
        # Hindi-specific normalization could go here
        pass
    
    return text.strip()


def format_currency(amount: float, currency: str = 'INR') -> str:
    """
    Format currency amount.
    
    Args:
        amount: Numeric amount
        currency: Currency code
        
    Returns:
        Formatted currency string
    """
    if currency == 'INR':
        if amount >= 10000000:  # 1 Crore
            return f"₹{amount/10000000:.2f} Crore"
        elif amount >= 100000:  # 1 Lakh
            return f"₹{amount/100000:.2f} Lakh"
        else:
            return f"₹{amount:,.0f}"
    return f"{amount} {currency}"


def truncate_text(text: str, max_length: int = 100, suffix: str = '...') -> str:
    """
    Truncate text to maximum length.
    
    Args:
        text: Input text
        max_length: Maximum length
        suffix: Suffix to add if truncated
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def safe_get(dictionary: Dict, key: str, default: Any = None) -> Any:
    """
    Safely get value from dictionary.
    
    Args:
        dictionary: Dictionary to search
        key: Key to find
        default: Default value if not found
        
    Returns:
        Value or default
    """
    return dictionary.get(key, default) if dictionary else default


def merge_dicts(base: Dict, override: Dict) -> Dict:
    """
    Merge two dictionaries, with override taking precedence.
    
    Args:
        base: Base dictionary
        override: Override dictionary
        
    Returns:
        Merged dictionary
    """
    result = base.copy()
    result.update(override)
    return result


def chunk_list(items: List, chunk_size: int) -> List[List]:
    """
    Split list into chunks.
    
    Args:
        items: List to chunk
        chunk_size: Size of each chunk
        
    Returns:
        List of chunks
    """
    return [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)]


def calculate_age(birth_date: str) -> Optional[int]:
    """
    Calculate age from birth date.
    
    Args:
        birth_date: Date string in YYYY-MM-DD format
        
    Returns:
        Age in years or None
    """
    from datetime import datetime
    try:
        birth = datetime.strptime(birth_date, '%Y-%m-%d')
        today = datetime.now()
        return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
    except (ValueError, TypeError):
        return None


def parse_income(income_text: str) -> Optional[float]:
    """
    Parse income from text (handles lakh/crore).
    
    Args:
        income_text: Income text
        
    Returns:
        Income as float or None
    """
    # Remove commas and spaces
    text = income_text.replace(',', '').replace(' ', '').lower()
    
    # Extract number
    match = re.search(r'(\d+(?:\.\d+)?)', text)
    if not match:
        return None
    
    amount = float(match.group(1))
    
    # Convert based on unit
    if 'crore' in text or 'cr' in text:
        return amount * 10000000
    elif 'lakh' in text or 'lac' in text:
        return amount * 100000
    
    return amount
