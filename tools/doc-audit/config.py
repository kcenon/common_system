"""Constants and configuration for the documentation audit tool."""

import re

# Required YAML frontmatter fields
REQUIRED_FIELDS = [
    "doc_id",
    "doc_title",
    "doc_version",
    "doc_date",
    "doc_status",
    "project",
    "category",
]

# Valid doc_status values
VALID_STATUSES = {"Draft", "Review", "Released", "Deprecated", "Accepted"}

# Valid category values
VALID_CATEGORIES = {
    "ARCH", "API", "GUID", "PERF", "PROJ", "MIGR",
    "FEAT", "QUAL", "SECU", "INTR", "ADR",
}

# doc_id format: PREFIX-CATEGORY-NNN
DOC_ID_PATTERN = re.compile(r"^[A-Z]{2,4}-[A-Z]{2,4}-\d{3}$")

# Semver pattern (loose)
SEMVER_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")

# ISO 8601 date pattern (YYYY-MM-DD)
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Markdown link pattern: [text](url)
LINK_PATTERN = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")

# Standard README sections (from issue #561)
STANDARD_SECTIONS = [
    "Overview",
    "Architecture",
    "Getting Started",
    "API Reference",
    "Features",
    "Configuration",
    "Integration",
    "Performance",
    "Testing",
    "Troubleshooting",
    "Contributing",
    "Changelog",
    "License",
]

# Project prefixes for all 14 ecosystem repositories
PROJECT_PREFIXES = {
    "common_system": "COM",
    "container_system": "CNT",
    "thread_system": "THR",
    "logger_system": "LOG",
    "database_system": "DBS",
    "monitoring_system": "MON",
    "network_system": "NET",
    "file_trans_system": "FTS",
    "messaging_system": "MSG",
    "pacs_system": "PAC",
    "pacs_bridge": "PBR",
    "dicom_viewer": "DCV",
    "vcpkg-registry": "VCP",
    "dcmtk-docker": "DCM",
}

# Ecosystem projects
ECOSYSTEM_PROJECTS = list(PROJECT_PREFIXES.keys())

# Severity levels
CRITICAL = "critical"
WARNING = "warning"
INFO = "info"
