"""reel-style-analyzer — measure short-video editing style parameters."""

from .analyze import Report, ToolError, analyze, to_markdown

__version__ = "0.1.0"
__all__ = ["Report", "ToolError", "analyze", "to_markdown", "__version__"]
