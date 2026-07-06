from datetime import UTC
from datetime import tzinfo


APP_NAME = "AI Knowledge Base Chatbot"
APP_VERSION = "0.1.0"
APP_DESCRIPTION = "A scalable foundation for an AI-powered internal knowledge base chatbot."
APP_AUTHOR = "AI Knowledge Base Chatbot Team"
API_PREFIX = "/api"

ALLOWED_FILE_EXTENSIONS = frozenset({".pdf"})
ALLOWED_MIME_TYPES = frozenset({"application/pdf"})
MAX_UPLOAD_SIZE_BYTES = 25 * 1024 * 1024
DEFAULT_PAGINATION_SIZE = 20
DEFAULT_TIMEZONE: tzinfo = UTC

PROCESSING_STATUS_PENDING = "pending"
PROCESSING_STATUS_PROCESSING = "processing"
PROCESSING_STATUS_COMPLETED = "completed"
PROCESSING_STATUS_FAILED = "failed"

CHUNK_MIN_SIZE = 500
CHUNK_MAX_SIZE = 800
CHUNK_OVERLAP = 100
EMBEDDING_MODEL = "text-embedding-3-small"
CHAT_MODEL = "gpt-4o-mini"
VECTOR_STORE_FILE = "vectors.json"
DEFAULT_TOP_K = 5
MAX_QUESTION_LENGTH = 2000
