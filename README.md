# Google ADK Code Checker Agent

An autonomous AI code analysis agent built using the **Google Agent Development Kit (ADK)**. 

The agent scans local workspaces or specific source code files, identifies bugs, security vulnerabilities (like SQL injection or bad exception handling), and PEP 8 formatting issues. It also suggests refactored code and applies patches if requested.

---

## 🛠️ Setup Instructions

### 1. Install Dependencies
Make sure you have Python 3.10+ installed. Install the required packages from `requirements.txt`:
```bash
pip install -r requirements.txt
```

### 2. Configure API Key
Create a `.env` file in the root folder of the project (if you don't already have one) and supply your Google Gemini API Key:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
```
*(Note: The agent accepts either `GOOGLE_API_KEY` or `GEMINI_API_KEY` environment variables).*

---

## 🚀 How to Use

You can run the script on any target file or directory on your machine. 

### 1. Shorter Shell Commands (Windows Batch Wrapper)
A Windows script `code-check.bat` is provided to make typing the command shorter.

*   **From the agent directory**:
    ```powershell
    # Analyze a directory
    .\code-check path/to/your/project

    # Analyze a single file
    .\code-check path/to/file.py
    ```

*   **From any directory globally**:
    ```powershell
    # Run the absolute path of the batch file
    "C:\Users\kaush\OneDrive\Desktop\code check agent\code-check" "C:\Users\kaush\OneDrive\Desktop\your_other_project"
    ```

> [!TIP]
> You can add `C:\Users\kaush\OneDrive\Desktop\code check agent` to your Windows system Environment Variable `PATH`. Once added, you can run it globally from *any* directory by simply typing:
> ```bash
> code-check path/to/project
> ```

---

### 2. Standard Python Command
If you prefer running the python file directly:
```bash
python run_agent.py path/to/your/project
```

### Show Detailed Tool Actions (Verbose Mode)
Use the `-v` / `--verbose` flag to see behind-the-scenes tool calls:
```bash
.\code-check path/to/your/project --verbose
```

---

## 🔬 Testing the Agent

We have provided a demo buggy folder `test_project` containing `sample.py` with several intentional errors (unused imports, potential division-by-zero, and a raw SQL injection vulnerability).

To verify the agent works, run:
```bash
python run_agent.py test_project
```

The agent will automatically:
1. Discover `sample.py` using `list_files`.
2. Inspect `sample.py` using `read_file`.
3. Provide a structured review of the issues and recommend fixes.
