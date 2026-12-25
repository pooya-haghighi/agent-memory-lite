"""agent-memory-lite: zero-dependency long-term memory for AI agents."""

from .store import Memory, MemoryStore
from .text import normalize, tokenize

__version__ = "0.1.0"
__all__ = ["Memory", "MemoryStore", "normalize", "tokenize", "__version__"]
