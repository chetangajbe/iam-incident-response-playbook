from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="iam-incident-response",
    version="1.0.0",
    author="Your Organization",
    author_email="team@example.com",
    description="Enterprise IAM Incident Response Playbook - SailPoint Connector Failure Framework",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/iam-incident-response-playbook",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Development Status :: 4 - Beta",
        "Intended Audience :: Information Technology",
        "Topic :: System :: Monitoring",
        "Topic :: System :: Systems Administration",
    ],
    python_requires=">=3.8",
    install_requires=[
        "requests>=2.31.0",
        "pydantic>=2.5.0",
        "python-dotenv>=1.0.0",
        "SQLAlchemy>=2.0.23",
        "fastapi>=0.104.1",
        "uvicorn>=0.24.0",
        "slack-sdk>=3.26.2",
        "python-servicenow>=0.6.1",
        "python-json-logger>=2.0.7",
        "redis>=5.0.1",
        "PyYAML>=6.0.1",
        "click>=8.1.7",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.3",
            "pytest-cov>=4.1.0",
            "black>=23.12.0",
            "flake8>=6.1.0",
            "mypy>=1.7.1",
        ],
        "all": [
            "psycopg2-binary>=2.9.9",
            "celery>=5.3.4",
            "prometheus-client>=0.19.0",
            "pandas>=2.1.4",
        ],
    },
    entry_points={
        "console_scripts": [
            "iam-incident-response=iam_incident_response.cli:main",
        ],
    },
)
