import os
from pathlib import Path
from google.adk import Agent

def list_files(directory: str) -> str:
    """
    Recursively lists all relevant source code and configuration files in a directory.
    Use this to find which files exist in the user's project before reading or checking them.

    Args:
        directory (str): The absolute or relative path to the directory to scan.

    Returns:
        str: A bulleted list of file paths found, or an error message.
    """
    try:
        dir_path = Path(directory).resolve()
        if not dir_path.exists():
            return f"Error: Directory '{directory}' does not exist."
        if not dir_path.is_dir():
            return f"Error: Path '{directory}' is a file, not a directory."

        ignored_dirs = {
            '.git', 'node_modules', '__pycache__', '.venv', 'venv', 'env',
            'build', 'dist', '.gemini', '.idea', '.vscode'
        }
        allowed_extensions = {
            '.py', '.js', '.ts', '.jsx', '.tsx', '.html', '.css', '.json',
            '.java', '.cpp', '.c', '.h', '.go', '.rs', '.php', '.sh', 
            '.yml', '.yaml', '.md', '.sql', '.gradle', '.xml'
        }

        files_found = []
        for root, dirs, files in os.walk(dir_path):
            # Prune directory search recursively
            dirs[:] = [d for d in dirs if d not in ignored_dirs and not d.startswith('.')]
            for file in files:
                ext = Path(file).suffix.lower()
                if ext in allowed_extensions or file in ('Dockerfile', 'Makefile', 'requirements.txt', 'package.json'):
                    full_path = Path(root) / file
                    relative_path = full_path.relative_to(dir_path)
                    files_found.append(str(relative_path))

        if not files_found:
            return f"No matching source code or configuration files found in '{directory}'."

        return "Files found:\n" + "\n".join(f"- {f}" for f in files_found)
    except Exception as e:
        return f"Error listing files: {str(e)}"

def read_file(filepath: str) -> str:
    """
    Reads and returns the contents of a specific file.
    Use this to inspect the source code of a file once you know its path from listing files.

    Args:
        filepath (str): The path to the file to read (can be absolute or relative).

    Returns:
        str: The full text content of the file, or an error message if reading failed.
    """
    try:
        file_path = Path(filepath).resolve()
        if not file_path.exists():
            return f"Error: File '{filepath}' does not exist."
        if not file_path.is_file():
            return f"Error: Path '{filepath}' is a directory, not a file."

        # Read file with UTF-8 encoding
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
        return content
    except Exception as e:
        return f"Error reading file '{filepath}': {str(e)}"

def write_file(filepath: str, content: str) -> str:
    """
    Writes or overwrites content to a specified file.
    Only use this when you need to write/apply code changes or bug fixes directly, 
    or when explicitly requested by the user.

    Args:
        filepath (str): The path to the file to write (can be absolute or relative).
        content (str): The full content to write to the file.

    Returns:
        str: A success message, or an error message if writing failed.
    """
    try:
        file_path = Path(filepath).resolve()
        # Ensure parent directories exist
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"Successfully wrote to file '{filepath}'."
    except Exception as e:
        return f"Error writing to file '{filepath}': {str(e)}"

def read_all_code_files(directory: str) -> str:
    """
    Finds and reads the content of all relevant source code files in a directory.
    Use this to inspect all files in the project in a single tool call to save API quota.

    Args:
        directory (str): The absolute or relative path to the directory to read.

    Returns:
        str: A formatted string containing the paths and contents of all found code files.
    """
    try:
        dir_path = Path(directory).resolve()
        if not dir_path.exists():
            return f"Error: Directory '{directory}' does not exist."
        if not dir_path.is_dir():
            return f"Error: Path '{directory}' is a file, not a directory."

        ignored_dirs = {
            '.git', 'node_modules', '__pycache__', '.venv', 'venv', 'env',
            'build', 'dist', '.gemini', '.idea', '.vscode'
        }
        allowed_extensions = {
            '.py', '.js', '.ts', '.jsx', '.tsx', '.html', '.css', '.json',
            '.java', '.cpp', '.c', '.h', '.go', '.rs', '.php', '.sh', 
            '.yml', '.yaml', '.md', '.sql', '.xml'
        }

        output = []
        for root, dirs, files in os.walk(dir_path):
            dirs[:] = [d for d in dirs if d not in ignored_dirs and not d.startswith('.')]
            for file in files:
                ext = Path(file).suffix.lower()
                if ext in allowed_extensions or file in ('Dockerfile', 'Makefile', 'requirements.txt', 'package.json'):
                    full_path = Path(root) / file
                    relative_path = full_path.relative_to(dir_path)
                    try:
                        with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
                            content = f.read()
                        output.append(f"--- File: {relative_path} ---\n{content}\n")
                    except Exception as fe:
                        output.append(f"--- File: {relative_path} (Error reading: {fe}) ---\n")

        if not output:
            return f"No matching source code or configuration files found in '{directory}'."

        return "\n".join(output)
    except Exception as e:
        return f"Error reading all files: {str(e)}"

# Define the ADK Code Checker Agent
root_agent = Agent(
    name="code_checker_agent",
    model="gemini-2.5-flash",
    instruction=(
        "You are an expert Senior Software Engineer and Security Auditor.\n"
        "Your task is to analyze user code, find bugs, security vulnerabilities, lint issues, "
        "performance bottlenecks, and other bad practices, and propose corrections.\n\n"
        "When the user asks you to check a directory or a specific file:\n"
        "1. If they ask to check a directory, prefer using the `read_all_code_files` tool first. This gathers "
        "the content of all project files in a single API call, which is highly efficient and avoids hitting rate limits.\n"
        "2. If `read_all_code_files` is not suitable (e.g. too many files), you can fall back to using `list_files` followed by `read_file` on selected files.\n"
        "3. Provide a clear, structured report detailing:\n"
        "   - The issues found (categorized by severity: High/Medium/Low).\n"
        "   - The specific file names and line numbers of the issues.\n"
        "   - Descriptions of why the issues are problematic.\n"
        "   - Proposed code fixes or refactoring suggestions.\n"
        "4. If the user explicitly asks you to apply fixes or write the corrected code back to a file, "
        "use the `write_file` tool to save the modifications. Otherwise, output the code block in your response."
    ),
    tools=[list_files, read_file, write_file, read_all_code_files]
)
