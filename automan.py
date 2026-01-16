#!/usr/bin/env python3
"""
AutoMan - Automatically generate man pages for programs on your system using AI
"""

import os
import sys
import argparse
import subprocess
import stat
from pathlib import Path
from typing import List, Set, Dict
import config


__version__ = "1.0.0"


class AutoMan:
    def __init__(self, start_paths: str = None, manpage_dir: str = None, verbose: bool = False):
        """
        Initialize AutoMan
        
        Args:
            start_paths: Colon-separated list of directories to scan (default: from config)
            manpage_dir: Directory where man pages will be stored (default: from config)
            verbose: Enable verbose output
        """
        self.start_paths = (start_paths or config.START_PATH).split(':')
        self.manpage_dir = manpage_dir or config.MANPAGE_DIRECTORY
        self.verbose = verbose
        self.programs_found: Set[str] = set()
        self.manpages_generated: List[str] = []
        self._actual_manpage_dir = None  # Will be set when saving first manpage
        
    def log(self, message: str):
        """Print log message if verbose mode is enabled"""
        if self.verbose:
            print(f"[AutoMan] {message}")
    
    def is_executable(self, filepath: Path) -> bool:
        """Check if a file is executable"""
        try:
            return filepath.is_file() and os.access(filepath, os.X_OK)
        except (OSError, PermissionError):
            return False
    
    def scan_directory(self, directory: str) -> List[str]:
        """
        Scan a directory for executable programs
        
        Args:
            directory: Path to directory to scan
            
        Returns:
            List of executable program names found
        """
        programs = []
        try:
            dir_path = Path(directory)
            if not dir_path.exists() or not dir_path.is_dir():
                self.log(f"Directory does not exist or is not accessible: {directory}")
                return programs
            
            self.log(f"Scanning directory: {directory}")
            
            for item in dir_path.iterdir():
                if item.is_file() and self.is_executable(item):
                    program_name = item.name
                    if program_name not in config.EXCLUDED_PROGRAMS:
                        programs.append(program_name)
                        self.programs_found.add(program_name)
                        
        except PermissionError:
            self.log(f"Permission denied: {directory}")
        except Exception as e:
            self.log(f"Error scanning {directory}: {e}")
            
        return programs
    
    def get_program_help(self, program_name: str) -> str:
        """
        Try to get help information from the program
        
        Args:
            program_name: Name of the program
            
        Returns:
            Help text from the program
        """
        help_text = ""
        
        # Try common help flags
        for flag in ['--help', '-h', '-help', 'help']:
            try:
                result = subprocess.run(
                    [program_name, flag],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.stdout:
                    help_text = result.stdout
                    break
                if result.stderr:
                    help_text = result.stderr
                    break
            except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
                continue
        
        # Try getting version info
        if not help_text:
            for flag in ['--version', '-v', '-V', 'version']:
                try:
                    result = subprocess.run(
                        [program_name, flag],
                        capture_output=True,
                        text=True,
                        timeout=5
                    )
                    if result.stdout:
                        help_text = result.stdout
                        break
                    if result.stderr:
                        help_text = result.stderr
                        break
                except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
                    continue
        
        return help_text
    
    def generate_manpage_content(self, program_name: str, help_text: str) -> str:
        """
        Generate man page content for a program
        
        Args:
            program_name: Name of the program
            help_text: Help text from the program
            
        Returns:
            Man page content in groff format
        """
        # Basic man page template
        manpage = f'''.TH {program_name.upper()} 1 "AutoMan Generated" "AutoMan {__version__}" "User Commands"
.SH NAME
{program_name} \\- command-line utility
.SH SYNOPSIS
.B {program_name}
[OPTIONS]
.SH DESCRIPTION
{program_name} is a command-line utility available on this system.
.PP
This man page was automatically generated by AutoMan.
'''
        
        if help_text:
            manpage += '''.SH OPTIONS
The following information was obtained from the program's help output:
.PP
.nf
'''
            # Escape special characters for groff format
            # Backslash must be escaped first
            escaped_help = help_text.replace('\\', '\\\\')
            # Escape dots at line start (groff control character)
            escaped_help = escaped_help.replace('\n.', '\n\\&.')
            # Escape single quotes at line start
            escaped_help = escaped_help.replace("\n'", "\n\\&'")
            manpage += escaped_help
            manpage += '''
.fi
'''
        else:
            manpage += '''.SH OPTIONS
Run with --help, -h, or similar flags for available options.
'''
        
        manpage += f'''.SH NOTES
This man page was automatically generated by AutoMan.
For more detailed information, please refer to the program's official documentation.
.SH SEE ALSO
Other related commands may be available. Use 'man -k {program_name}' to search.
'''
        
        return manpage
    
    def save_manpage(self, program_name: str, content: str) -> bool:
        """
        Save man page to disk
        
        Args:
            program_name: Name of the program
            content: Man page content
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Create manpage directory if it doesn't exist
            # Man pages should be in a man1 subdirectory
            manpage_dir_path = Path(self.manpage_dir)
            # Check if the path already ends with a man section directory (man1, man2, etc.)
            if not manpage_dir_path.name.startswith('man') or not manpage_dir_path.name[3:].isdigit():
                manpage_dir_path = manpage_dir_path / 'man1'
            manpage_dir_path.mkdir(parents=True, exist_ok=True)
            
            # Store the actual directory where files are saved
            self._actual_manpage_dir = str(manpage_dir_path)
            
            # Save man page
            manpage_file = manpage_dir_path / f"{program_name}.1"
            manpage_file.write_text(content)
            
            self.log(f"Generated man page: {manpage_file}")
            self.manpages_generated.append(program_name)
            return True
            
        except PermissionError:
            print(f"Error: Permission denied writing to {self.manpage_dir}")
            print(f"Try running with sudo or specify a different directory with --manpage-dir")
            return False
        except Exception as e:
            self.log(f"Error saving man page for {program_name}: {e}")
            return False
    
    def generate_manpages(self):
        """Main method to generate man pages for all found programs"""
        print(f"AutoMan v{__version__} - Automatic Man Page Generator")
        print(f"=" * 60)
        
        # Scan all directories
        print(f"\nScanning directories: {', '.join(self.start_paths)}")
        all_programs = []
        for directory in self.start_paths:
            programs = self.scan_directory(directory)
            all_programs.extend(programs)
        
        print(f"\nFound {len(self.programs_found)} unique programs")
        
        if not self.programs_found:
            print("No programs found to generate man pages for.")
            return
        
        # Apply max programs limit if set
        programs_to_process = list(self.programs_found)
        if config.MAX_PROGRAMS > 0:
            programs_to_process = programs_to_process[:config.MAX_PROGRAMS]
            print(f"Processing first {len(programs_to_process)} programs (MAX_PROGRAMS={config.MAX_PROGRAMS})")
        
        print(f"\nGenerating man pages in: {self.manpage_dir}")
        print(f"Progress: ", end='', flush=True)
        
        # Generate man pages
        success_count = 0
        for i, program_name in enumerate(programs_to_process):
            # Get help text
            help_text = self.get_program_help(program_name)
            
            # Generate man page content
            content = self.generate_manpage_content(program_name, help_text)
            
            # Save man page
            if self.save_manpage(program_name, content):
                success_count += 1
            
            # Show progress
            if (i + 1) % 10 == 0 or (i + 1) == len(programs_to_process):
                print(f"{i + 1}/{len(programs_to_process)}", end=' ', flush=True)
        
        print(f"\n\nComplete!")
        print(f"Successfully generated {success_count} man pages")
        print(f"\nYou can now view man pages with: man <program_name>")
        
        # Get the actual directory where files were saved
        actual_dir = self._actual_manpage_dir or self.manpage_dir
        parent_dir = str(Path(actual_dir).parent) if self._actual_manpage_dir else self.manpage_dir
        
        if parent_dir != "/usr/share/man" and parent_dir not in os.environ.get('MANPATH', ''):
            print(f"\nNote: You may need to add {parent_dir} to your MANPATH:")
            print(f"  export MANPATH={parent_dir}:$MANPATH")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='AutoMan - Automatically generate man pages for programs on your system',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          # Scan default directories
  %(prog)s --start-path /usr/bin    # Scan specific directory
  %(prog)s --verbose                # Show detailed progress
  %(prog)s --version                # Show version
  
Environment Variables:
  AUTOMAN_START_PATH      Colon-separated list of directories to scan
  AUTOMAN_MANPAGE_DIR     Directory for generated man pages
  AUTOMAN_MAX_PROGRAMS    Maximum number of programs to process (0=unlimited)
        """
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version=f'%(prog)s {__version__}'
    )
    
    parser.add_argument(
        '--start-path',
        type=str,
        help='Colon-separated list of directories to scan for programs'
    )
    
    parser.add_argument(
        '--manpage-dir',
        type=str,
        help='Directory where man pages will be stored'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )
    
    args = parser.parse_args()
    
    # Create AutoMan instance and run
    automan = AutoMan(
        start_paths=args.start_path,
        manpage_dir=args.manpage_dir,
        verbose=args.verbose
    )
    
    try:
        automan.generate_manpages()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
