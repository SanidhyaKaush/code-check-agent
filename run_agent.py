import os
import sys

# Locate the directory where this script resides
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# Add it to system path so Python can find agent.py from any working directory
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import argparse
import asyncio
from dotenv import load_dotenv
from google.genai import types
from google.adk import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from agent import root_agent

# Load environment variables from the .env file located in the script's directory
load_dotenv(os.path.join(SCRIPT_DIR, '.env'))

# Ensure GEMINI_API_KEY is set (using GOOGLE_API_KEY as fallback if necessary)
if 'GOOGLE_API_KEY' in os.environ and 'GEMINI_API_KEY' not in os.environ:
    os.environ['GEMINI_API_KEY'] = os.environ['GOOGLE_API_KEY']

if not os.environ.get('GEMINI_API_KEY'):
    print("Error: GEMINI_API_KEY (or GOOGLE_API_KEY) is not set in environment or .env file.")
    sys.exit(1)

def print_event(event, verbose=False):
    """Prints the event in a clean, user-friendly format."""
    if not event.content or not event.content.parts:
        return

    for part in event.content.parts:
        # If it's a tool call (function call)
        if part.function_call:
            args_str = str(part.function_call.args)
            if len(args_str) > 120:
                args_str = args_str[:117] + "..."
            print(f"\n[Tool Call] {part.function_call.name}({args_str})")
        # If it's a tool response
        elif part.function_response:
            resp_str = str(part.function_response.response)
            if len(resp_str) > 120:
                resp_str = resp_str[:117] + "..."
            print(f"[Tool Response] {part.function_response.name} -> {resp_str}")
        # If it contains text content
        elif part.text:
            # We print streaming text chunks directly
            # For non-partial final events, we print a newline
            sys.stdout.write(part.text)
            sys.stdout.flush()

async def execute_agent_turn(runner, user_id: str, session_id: str, message: types.Content, verbose: bool, max_retries=3, retry_delay=4):
    printed_len = 0
    for attempt in range(max_retries):
        try:
            async for event in runner.run_async(
                user_id=user_id,
                session_id=session_id,
                new_message=message
            ):
                if not event.content or not event.content.parts:
                    continue

                for part in event.content.parts:
                    if part.function_call:
                        if verbose:
                            args_str = str(part.function_call.args)
                            print(f"\n[Calling Tool] {part.function_call.name}({args_str})")
                        else:
                            print(f"\n[Tool Call] {part.function_call.name}...")
                        printed_len = 0 # reset text length for next text chunk
                    elif part.function_response:
                        if verbose:
                            resp_str = str(part.function_response.response)
                            print(f"[Tool Result] {part.function_response.name} -> {resp_str}\n")
                        else:
                            print(f"[Tool Response] Done.")
                        printed_len = 0
                    elif part.text:
                        text = part.text
                        if event.partial:
                            # In streaming mode, text is accumulated. We print only the new part.
                            if len(text) > printed_len:
                                chunk = text[printed_len:]
                                sys.stdout.write(chunk)
                                sys.stdout.flush()
                                printed_len = len(text)
                        else:
                            # If it's the final non-partial event, print any remaining text or just finish
                            if len(text) > printed_len:
                                sys.stdout.write(text[printed_len:])
                                sys.stdout.flush()
                            print() # End of message newline
                            printed_len = 0
            break  # Exit retry loop on success
        except Exception as e:
            err_msg = str(e)
            is_transient = "503" in err_msg or "UNAVAILABLE" in err_msg or "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg
            if is_transient and attempt < max_retries - 1:
                clean_err = err_msg.split('{')[0].strip() if '{' in err_msg else err_msg.split('\n')[0].strip()
                print(f"\n[Warning] API returned transient error ({clean_err}). Retrying in {retry_delay}s... (Attempt {attempt+1}/{max_retries})")
                await asyncio.sleep(retry_delay)
                retry_delay *= 2
                printed_len = 0
            else:
                raise e

async def run_agent_workflow(target_path: str, is_dir: bool, verbose: bool):
    session_service = InMemorySessionService()
    runner = Runner(
        app_name="code_checker",
        agent=root_agent,
        session_service=session_service,
        auto_create_session=True
    )

    user_id = "local_user"
    session_id = "session_1"

    # Construct the initial user prompt based on target path
    path_type = "directory" if is_dir else "file"
    prompt = f"Please check the {path_type} located at '{target_path}'."
    
    new_message = types.Content(
        role="user",
        parts=[types.Part(text=prompt)]
    )

    print("=" * 60)
    print(f"[Start] Initializing Code Checker Agent...")
    print(f"[Target] {path_type}: {os.path.abspath(target_path)}")
    print("=" * 60)
    print()

    await execute_agent_turn(runner, user_id, session_id, new_message, verbose)

    print("\n" + "=" * 60)
    print("[Success] Analysis Complete.")
    print("=" * 60)

    # Ask the user if they want to fix the problems
    try:
        user_choice = input("\nDo you want to fix the problems? (yes/no): ").strip().lower()
        if user_choice in ('yes', 'y'):
            print("\n" + "=" * 60)
            print("[Action] Fixing vulnerabilities...")
            print("=" * 60)
            print()

            fix_prompt = "Please fix the identified vulnerabilities by writing the corrected code back to the files."
            fix_message = types.Content(
                role="user",
                parts=[types.Part(text=fix_prompt)]
            )
            await execute_agent_turn(runner, user_id, session_id, fix_message, verbose)

            print("\n" + "=" * 60)
            print("[Success] Fixing Complete.")
            print("=" * 60)
        else:
            print("\nFixing skipped by user.")
    except Exception as e:
        print(f"\nAn error occurred during fixing: {e}")

def main():
    parser = argparse.ArgumentParser(description="Google ADK Code Checker Agent CLI")
    parser.add_argument("path", nargs="?", default=".", help="Path to the directory or file to check (default: current directory)")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print detailed tool calls and responses")
    args = parser.parse_args()

    target_path = args.path
    if not os.path.exists(target_path):
        print(f"Error: Path '{target_path}' does not exist.")
        sys.exit(1)

    is_dir = os.path.isdir(target_path)
    
    try:
        asyncio.run(run_agent_workflow(target_path, is_dir, args.verbose))
    except KeyboardInterrupt:
        print("\nAgent run cancelled by user.")
    except Exception as e:
        print(f"\nAn error occurred during execution: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
