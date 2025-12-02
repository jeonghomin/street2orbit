"""
Configuration file for location inference system
"""

import os

# Directory paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_FOLDER = '/home/mjh/selenium/University-Release/test/query_street'
OUTPUT_BASE = os.path.join(BASE_DIR, 'results')
ASSETS_DIR = os.path.join(BASE_DIR, 'assets')

# Retrieval evaluation paths
STREET_DIR = '/home/mjh/selenium/University-Release/test/query_street'
SATELLITE_DIR = '/home/mjh/selenium/University-Release/test/gallery_satellite'
RESULTS_DIR = os.path.join(BASE_DIR, 'results')

# Google Maps API Key
GOOGLE_MAPS_API_KEY = 'AIzaSyAzsD6eYolLgTIW3SnEFTypyBxVlqBCXX0'

# LLM Settings
LLM_MODEL = "mistral"
LLM_TIMEOUT = 90

# Search settings
LANGUAGE = "en-US"
REGION = "US"
MAX_RELATED_TERMS = 5
MAX_URLS_PER_IMAGE = 5
MIN_TEXT_EXTRACTION = 2

# Image processing
TARGET_IMAGE = "1.jpg"  # Process only first image per folder
MAP_FILENAME = "map.png"

# Timeouts
TEXT_EXTRACTION_TIMEOUT = 30
HTTP_REQUEST_TIMEOUT = 10

