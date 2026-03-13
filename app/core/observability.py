import logging

from langfuse import Langfuse, get_client
from langfuse.langchain import CallbackHandler

from app.core.config import settings

logger = logging.getLogger(__name__)

# Global references
langfuse = None
langfuse_handler = None


def init_observability():
    """Initialize Langfuse observability and LangChain callback handler."""
    global langfuse, langfuse_handler

    if not settings.langfuse_public_key or not settings.langfuse_secret_key:
        logger.warning("Langfuse credentials not provided. Observability DISABLED.")
        return

    try:
        # Initialize Langfuse client (singleton)
        Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )

        # Get client instance
        langfuse = get_client()

        # Create LangChain callback handler
        langfuse_handler = CallbackHandler()

        logger.info("Langfuse observability initialized successfully.")

    except Exception as e:
        logger.exception(f"Failed to initialize Langfuse: {e}")


def get_langfuse_handler():
    """Return LangChain callback handler."""
    return langfuse_handler