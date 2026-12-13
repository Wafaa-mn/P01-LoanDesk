
from __future__ import annotations

from datetime import date
from pathlib import Path


                     
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output"


             
LOANS_FILE = DATA_DIR / "loans_team.csv"
ASSETS_FILE = DATA_DIR / "assets.csv"
BORROWERS_FILE = DATA_DIR / "borrowers.csv"
DEV_SET_FILE = DATA_DIR / "llm_dev_set.csv"


                              
AS_OF_DATE = date(2026, 10, 30)


                                         
REQUIRED_LOAN_COLUMNS = {
    "LoanID",
    "AssetID",
    "BorrowerID",
    "Purpose",
    "LoanDate",
    "DueDate",
    "ReturnedDate",
    "DeskNote",
}


                       
ALLOWED_PURPOSES = {
    "Course",
    "Thesis",
    "Event",
    "Research",
}


                           
VALIDATION_ORDER = [
    "MISSING_ID",
    "DUPLICATE_ID",
    "UNKNOWN_REFERENCE",
    "INVALID_DATE",
    "INVALID_VALUE",
]

                               
HOLIDAY_API_URL = (
    "https://date.nager.at/api/v3/PublicHolidays/2026/HU"
)

                                     
CACHE_DIR = OUTPUT_DIR / "cache"
HOLIDAY_CACHE_FILE = CACHE_DIR / "public_holidays_2026_HU.json"

                                 
API_TIMEOUT = 10

                 
DATABASE_FILE = OUTPUT_DIR / "project.sqlite"


                                             
GEMINI_MODEL = "gemini-3.1-flash-lite"

                   
EXTRACTIONS_FILE = OUTPUT_DIR / "extractions.csv"

                                   
LLM_DEV_EVAL_FILE = OUTPUT_DIR / "llm_dev_eval.csv"

                                       
EXTRACTION_CACHE_DIR = CACHE_DIR / "gemini_extractions"

                                
GEMINI_MAX_ATTEMPTS = 3
GEMINI_RETRY_DELAY = 2
