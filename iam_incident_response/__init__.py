"""
Enterprise IAM Incident Response Playbook

A comprehensive Python-based incident response framework for SailPoint IAM environments.
"""

__version__ = "1.0.0"
__author__ = "Your Organization"
__email__ = "team@example.com"
__description__ = "SailPoint Connector Failure Response Framework"

from .core.engine import IncidentResponseEngine
from .integrations.sailpoint import SailPointConnector

__all__ = [
    "IncidentResponseEngine",
    "SailPointConnector",
    "__version__",
]
