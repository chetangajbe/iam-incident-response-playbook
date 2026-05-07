"""Custom exceptions for IAM incident response"""


class IAMException(Exception):
    """Base exception for IAM incident response"""
    pass


class IncidentException(IAMException):
    """Exception for incident operations"""
    pass


class RemediationException(IAMException):
    """Exception for remediation operations"""
    pass


class SailPointException(IAMException):
    """Exception for SailPoint operations"""
    pass


class ConfigurationException(IAMException):
    """Exception for configuration issues"""
    pass


class ValidationException(IAMException):
    """Exception for validation failures"""
    pass
