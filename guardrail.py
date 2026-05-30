import os
import datetime
import time
from typing import List, Optional
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


# Global System Configurations
WATCH_DIRECTORY = WATCH_DIRECTORY
RULES_FILE_PATH = ".guardrail/rules/industrial_rules.txt"
REPORTS_OUTPUT_DIR = ".guardrail/reports"
# ==========================================
# 1. DEFINE THE STRUCTURED RESPONSE SCHEMA
# ==========================================
class Violation(BaseModel):
    file_path: str = Field(description="The path to the file that was analyzed.")
    line_number: Optional[int] = Field(None, description="Line number of the violation, if applicable.")
    severity: str = Field(description="CRITICAL, WARNING, or STYLE.")
    rule_id: str = Field(description="The short identifier of the rule violated (e.g., CONFIG_01).")
    message: str = Field(description="Clear explanation of the error and how to fix it.")

class GuardrailReport(BaseModel):
    status: str = Field(description="PASSED or FAILED based on CRITICAL errors.")
    summary: str = Field(description="A concise narrative summary of the analysis.")
    violations: List[Violation] = Field(default=[], description="List of all detected schema or style anomalies.")


# ==========================================
# 2. THE GEMINI ANALYSIS CORE
# ==========================================
def analyze_file_with_gemini(file_path: str, content: str) -> GuardrailReport:
    client = genai.Client()
    
    # Dynamically load the rulebook file from our dedicated rules folder
    rules_path = RULES_FILE_PATH
    if os.path.exists(rules_path):
        with open(rules_path, "r", encoding="utf-8") as rules_file:
            rulebook = rules_file.read()
    else:
        # Fallback if the file is missing
        rulebook = "Enforce standard formatting, type definitions, and schema consistency thresholds."

    prompt = f"""
    You are a rigorous Static Code Analyzer and Systems Validation Engineer. 
    Analyze the contents of the file at path: '{file_path}'.
    Cross-reference the code or configuration against this rulebook:
    {rulebook}

    Target File Content:
    ---
    {content}
    ---
    Evaluate thoroughly and populate the response structure precisely.
    """

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=GuardrailReport,
            temperature=0.1,  
        ),
    )
    
    return GuardrailReport.model_validate_json(response.text)


# ==========================================
# 3. MARKDOWN REPORT GENERATOR
# ==========================================
def generate_markdown_artifact(report: GuardrailReport, file_name: str) -> str:
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status_icon = "✅ PASSED" if report.status == "PASSED" else "❌ FAILED"
    
    md = f"# Guardrail CI Report: `{file_name}`\n"
    md += f"**Timestamp:** {timestamp} | **Status:** {status_icon}\n\n"
    md += f"### Summary\n{report.summary}\n\n"
    md += "### Core Violations Matrix\n\n"
    
    if not report.violations:
        md += "*No structural anomalies or style rules violated. Codebase looks pristine.*\n"
        return md
        
    md += "| Line | Severity | Rule ID | Description |\n"
    md += "| :--- | :--- | :--- | :--- |\n"
    for v in report.violations:
        line_str = f"`L{v.line_number}`" if v.line_number else "N/A"
        md += f"| {line_str} | **{v.severity}** | `{v.rule_id}` | {v.message} |\n"
        
    return md


# ==========================================
# 4. REAL-TIME DIRECTORY WATCHER
# ==========================================
class CodeGuardrailHandler(FileSystemEventHandler):
    def on_modified(self, event):
        if event.is_directory or ".guardrail" in event.src_path:
            return
            
        # Target only explicitly supported software formats
        SUPPORTED_EXTENSIONS = ('.json', '.yaml', '.yml', '.py', '.cpp', '.h', '.txt')
        if not event.src_path.lower().endswith(SUPPORTED_EXTENSIONS):
            return
            
        if event.is_directory or ".guardrail" in event.src_path:
            return
            
        print(f"\n[🔄 Change Detected]: {event.src_path} processing...")
        
        try:
            with open(event.src_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                
            if not content.strip():
                return
                
            # 1. Run the evaluation engine
            report_data = analyze_file_with_gemini(event.src_path, content)
            markdown_output = generate_markdown_artifact(report_data, os.path.basename(event.src_path))
            
            # 2. DEFINE THE PATHS AND STRINGS FIRST
            safe_name = os.path.basename(event.src_path).replace(".", "_")
            artifact_path = f"{REPORTS_OUTPUT_DIR}/report_{safe_name}.md"
            
            # 3. Write the file to disk
            with open(artifact_path, "w", encoding="utf-8") as art_file:
                art_file.write(markdown_output)
                
            # 4. NOW WE CAN SAFELY PRINT (artifact_path exists!)
            print(f"[📊 Analysis Complete]: Report generated at {artifact_path}")
            print(f"Result Status: {report_data.status}")
            
            if report_data.violations:
                print("⚠️  Violations Found:")
                for violation in report_data.violations:
                    line_info = f"Line {violation.line_number}: " if violation.line_number else ""
                    print(f"   - [{violation.rule_id}] ({violation.severity}) {line_info}{violation.message}")
            
        except Exception as e:
            print(f"❌ Error compiling guardrail: {str(e)}")

if __name__ == "__main__":
    # Check for credentials before spinning up the file observer
    if not os.environ.get("GEMINI_API_KEY"):
        print("❌ Error: GEMINI_API_KEY environment variable is not set.")
        print("Please run: $env:GEMINI_API_KEY='your_key' before executing.")
        exit(1)

    path_to_watch = "./mock_project"

    path_to_watch = "./mock_project"
    event_handler = CodeGuardrailHandler()
    observer = Observer()
    observer.schedule(event_handler, path=path_to_watch, recursive=True)
    
    print(f"🚀 System Guardrail Active. Watching directory: '{path_to_watch}'...")
    observer.start()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()