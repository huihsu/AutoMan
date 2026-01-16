"""
Configuration file for AutoMan
"""

import os

# The directory from which the scanning process will begin
START_PATH = os.environ.get('AUTOMAN_START_PATH', '/usr/local/bin:/usr/bin:/bin')

# The directory where the generated man pages will be stored
# Note: The script will automatically create a man1 subdirectory if needed
MANPAGE_DIRECTORY = os.environ.get('AUTOMAN_MANPAGE_DIR', '/usr/local/share/man')

# AI model to use for generating man pages (placeholder for future AI integration)
AI_MODEL = os.environ.get('AUTOMAN_AI_MODEL', 'gpt-3.5-turbo')

# Maximum number of programs to process (0 means no limit)
try:
    MAX_PROGRAMS = int(os.environ.get('AUTOMAN_MAX_PROGRAMS', '0'))
except ValueError:
    MAX_PROGRAMS = 0

# Excluded programs (common system binaries that don't need man pages)
EXCLUDED_PROGRAMS = {
    '[', '[[', 'test', 'true', 'false', 'yes', 'no',
}

# File extensions to consider as executables
EXECUTABLE_EXTENSIONS = {
    '.sh', '.bash', '.py', '.pl', '.rb', '.js', '.php', ''
}
