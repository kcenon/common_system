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
    "COMP", "COOK", "TUT",
}

# doc_id format: PREFIX-CATEGORY-NNN
DOC_ID_PATTERN = re.compile(r"^[A-Z]{2,4}-[A-Z]{2,4}-\d{3}$")

# Semver pattern (loose)
SEMVER_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")

# ISO 8601 date pattern (YYYY-MM-DD)
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Markdown link pattern: [text](url)
LINK_PATTERN = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")

# Concise README limits and parity thresholds
README_MAX_LINES = 300
README_PARITY_MIN_RATIO = 0.70

# Subdirectories whose README*.md files are audited for link integrity
ACTIVE_SUBDIR_README_ROOTS = ("examples", "benchmarks", "tests", "samples")

# Build/dependency directory exclusions for recursive discovery
EXCLUDED_DIRS = {
    ".git", "build", "cmake-build-debug", "cmake-build-release",
    "_deps", "vcpkg_installed", "third_party", "extern", "external",
    "node_modules", ".venv", "venv", "fixtures", "archive", "templates",
}

# Legacy root files that should not linger once superseded
LEGACY_ROOT_FILES = ("DOC_REVIEW_REPORT.md",)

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
