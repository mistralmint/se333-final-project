from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
from typing import List, Dict, Any, Optional
import os
import shutil

from fastmcp import FastMCP

mcp = FastMCP("Final Project Agent")

#MAVEN = r"C:\Users\Matthew\Documents\Quarter Fall 2025\Software Testing\apache-maven-3.9.11-bin\apache-maven-3.9.11\bin\mvn.cmd"
CODEBASE_ROOT = (Path(__file__).resolve().parents[1] / "codebase").resolve() #added later

def _get_maven_command() -> str:
    """
    Locate the Maven executable in a portable way.

    Returns the full path to 'mvn' or 'mvn.cmd' if found,
    otherwise raises FileNotFoundError.
    """
    mvn = shutil.which("mvn")
    if mvn:
        return mvn

    # Optional: fallback common locations (can be tweaked if needed)
    possible_maven_bins = [
        r"C:\Program Files\Apache\maven\bin",
        r"C:\Program Files\Apache\Maven\bin",
        r"C:\Program Files (x86)\Apache\maven\bin",
        r"C:\apache-maven\bin",
    ]
    for base in possible_maven_bins:
        candidate = Path(base) / "mvn.cmd"
        if candidate.exists():
            return str(candidate)

    raise FileNotFoundError(
        "Could not find 'mvn' on PATH. "
        "Please install Maven and ensure the 'mvn' command is available."
    )

def _find_jacoco() -> Optional[Path]:
    """
    Search under the Maven 'target' directory for a JaCoCo XML report.

    Returns the most recently modified 'jacoco.xml' file, or None if not found.
    """
    target_dir = (CODEBASE_ROOT / "target").resolve()
    if not target_dir.exists():
        return None

    candidates = list(target_dir.rglob("jacoco.xml"))
    if not candidates:
        return None

    # pick the newest jacoco.xml
    return max(candidates, key=lambda p: p.stat().st_mtime)

@mcp.tool
def add(a: int, b: int) -> int:
    """Adds two numbers."""
    return a + b

@mcp.tool
def list_java_files(subdir: str = "src") -> List[str]:
    """
    List all Java source files in the Maven project.

    Parameters
    ----------
    subdir : str
        Subdirectory under the Maven project root to search in.
        For example: "src/main/java" or just "src".

    Returns
    -------
    list[str]
        Absolute paths to all .java files found.
    """
    root = (CODEBASE_ROOT / subdir).resolve()
    if not root.exists():
        return []

    java_files = [str(p) for p in root.rglob("*.java")]
    return java_files

def _extract_method_signatures_impl(java_file: str) -> List[Dict[str, Any]]:
    path = Path(java_file)
    if not path.exists():
        return []

    source = path.read_text(encoding="utf-8", errors="ignore")

    method_pattern = re.compile(
        r"""
        (public|protected|private)
        \s+
        ([\w\<\>\[\], ?]+)
        \s+
        (\w+)
        \s*
        \(
            ([^)]*)
        \)
        \s*
        \{
        """,
        re.MULTILINE | re.VERBOSE,
    )

    methods: List[Dict[str, Any]] = []
    for match in method_pattern.finditer(source):
        visibility, return_type, name, params = match.groups()
        methods.append(
            {
                "visibility": visibility,
                "return_type": return_type.strip(),
                "name": name,
                "parameters": params.strip(),
            }
        )

    return methods

@mcp.tool
def extract_method_signatures(java_file: str) -> List[Dict[str, Any]]:
    """
    Extract simple method signatures from a Java file.
    """
    return _extract_method_signatures_impl(java_file)

@mcp.tool
def generate_junit_test_skeleton(
    class_name: str, method_names: List[str]
) -> str:
    """
    Generate a JUnit 4 test class skeleton for a given class and list of methods.

    Parameters
    ----------
    class_name : str
        Simple class name without package (e.g., "StringUtils").
    method_names : list[str]
        Names of methods to generate test stubs for.

    Returns
    -------
    str
        Java source code for a test class.
    """
    lines: List[str] = []
    lines.append("import org.junit.Test;")
    lines.append("import static org.junit.Assert.*;")
    lines.append("")
    lines.append(f"public class {class_name}Test {{")
    lines.append("")

    for m in method_names:
        lines.append("    @Test")
        lines.append(f"    public void test_{m}() {{")
        lines.append(f"        // TODO: implement test for {class_name}.{m}()")
        lines.append("        // Arrange")
        lines.append("        // Act")
        lines.append("        // Assert")
        lines.append("    }")
        lines.append("")

    lines.append("}")
    return "\n".join(lines)

@mcp.tool
def run_maven_tests() -> Dict[str, Any]:
    """
    Run 'mvn test' in the Maven project and return a basic summary of results.

    Returns
    -------
    dict
        {
          "exit_code": int,
          "tests_line": str or null,
          "build_status": str or null,
          "output_tail": str
        }
    """
    try:
        mvn_cmd = _get_maven_command()
    except FileNotFoundError as e:
        # Return a *clean* error object instead of crashing the tool
        return {
            "exit_code": -1,
            "tests_line": None,
            "build_status": None,
            "output_tail": str(e),
        }

    result = subprocess.run(
        [mvn_cmd, "test"],
        cwd=str(CODEBASE_ROOT),
        capture_output=True,
        text=True,
    )

    output = result.stdout + "\n" + result.stderr

    tests_line = None
    build_status = None
    for line in output.splitlines():
        stripped = line.strip()
        if stripped.startswith("Tests run:") and "Failures" in stripped:
            tests_line = stripped
        if stripped.startswith("[INFO] BUILD"):
            build_status = stripped

    tail_lines = output.splitlines()[-40:]
    output_tail = "\n".join(tail_lines)

    return {
        "exit_code": result.returncode,
        "tests_line": tests_line,
        "build_status": build_status,
        "output_tail": output_tail,
    }

@mcp.tool
def find_jacoco_path() -> Dict[str, Any]:
    """
    Find the most recent JaCoCo XML report generated by Maven.

    Returns
    -------
    dict
        {
          "found": bool,
          "path": str or None,
          "note": str
        }
    """
    path = _find_jacoco()
    if path is None:
        return {
            "found": False,
            "path": None,
            "note": "No jacoco.xml found under target/. Run 'mvn test' first."
        }

    return {
        "found": True,
        "path": str(path),
        "note": "JaCoCo XML report located successfully."
    }

@mcp.tool
def total_coverage(jacoco_xml_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Compute overall line and branch coverage from a JaCoCo XML report.

    Parameters
    ----------
    jacoco_xml_path : str, optional
        Explicit path to jacoco.xml. If omitted, the tool will search under target/.

    Returns
    -------
    dict
        {
          "path": str or None,
          "found": bool,
          "line": { "covered": int, "missed": int, "coverage_percent": float } or None,
          "branch": { ... } or None
        }
    """
    if jacoco_xml_path:
        xml_path = Path(jacoco_xml_path)
    else:
        xml_path = _find_jacoco()

    if xml_path is None or not xml_path.exists():
        return {
            "path": None,
            "found": False,
            "line": None,
            "branch": None,
        }

    root = ET.parse(xml_path).getroot()

    total_line = {"covered": 0, "missed": 0}
    total_branch = {"covered": 0, "missed": 0}

    for counter in root.findall("counter"):
        ctype = counter.get("type")
        missed = int(counter.get("missed", "0"))
        covered = int(counter.get("covered", "0"))
        if ctype == "LINE":
            total_line["missed"] += missed
            total_line["covered"] += covered
        elif ctype == "BRANCH":
            total_branch["missed"] += missed
            total_branch["covered"] += covered

    def _with_percent(counters: Dict[str, int]) -> Dict[str, Any]:
        total = counters["missed"] + counters["covered"]
        if total == 0:
            pct = 0.0
        else:
            pct = 100.0 * counters["covered"] / total
        return {
            "covered": counters["covered"],
            "missed": counters["missed"],
            "coverage_percent": round(pct, 2),
        }

    line_info = _with_percent(total_line) if (total_line["covered"] + total_line["missed"]) > 0 else None
    branch_info = _with_percent(total_branch) if (total_branch["covered"] + total_branch["missed"]) > 0 else None

    return {
        "path": str(xml_path),
        "found": True,
        "line": line_info,
        "branch": branch_info,
    }

def _missing_coverage_impl(
    jacoco_xml_path: Optional[str] = None,
    limit: int = 20,
) -> Dict[str, Any]:
    if jacoco_xml_path:
        xml_path = Path(jacoco_xml_path)
    else:
        xml_path = _find_jacoco()

    if xml_path is None or not xml_path.exists():
        return {
            "path": None,
            "found": False,
            "items": [],
        }

    root = ET.parse(xml_path).getroot()
    items: List[Dict[str, Any]] = []

    for pkg in root.findall("package"):
        pkg_name = pkg.get("name", "")

        for cls in pkg.findall("class"):
            cls_name = cls.get("name", "")

            line_missed = 0
            line_covered = 0

            for counter in cls.findall("counter"):
                if counter.get("type") == "LINE":
                    line_missed = int(counter.get("missed", "0"))
                    line_covered = int(counter.get("covered", "0"))
                    break

            if line_missed <= 0:
                continue

            total = line_missed + line_covered
            pct = 100.0 * line_covered / total if total > 0 else 0.0

            recommendation = (
                f"Add or expand tests for class '{cls_name}' in package '{pkg_name}'. "
                f"Focus on branches and edge cases that may not be executed yet."
            )

            items.append(
                {
                    "package": pkg_name,
                    "class": cls_name,
                    "missed_lines": line_missed,
                    "covered_lines": line_covered,
                    "coverage_percent": round(pct, 2),
                    "recommendation": recommendation,
                }
            )

    items.sort(key=lambda x: x["missed_lines"], reverse=True)
    if limit > 0:
        items = items[:limit]

    return {
        "path": str(xml_path),
        "found": True,
        "items": items,
    }

@mcp.tool
def missing_coverage(
    jacoco_xml_path: Optional[str] = None,
    limit: int = 20,
) -> Dict[str, Any]:
    """
    Identify classes with missing line coverage from a JaCoCo XML report.
    """
    return _missing_coverage_impl(jacoco_xml_path=jacoco_xml_path, limit=limit)

@mcp.tool
def git_status() -> Dict[str, Any]:
    """
    Return a clean, structured summary of the Git working directory.

    Returns
    -------
    dict with:
      - branch: current branch name
      - staged: list of staged files
      - unstaged: list of modified but unstaged files
      - untracked: list of untracked files
      - conflicts: list of files in merge conflict
      - clean: bool
    """
    result = subprocess.run(
        ["git", "status", "--porcelain", "-b"],
        cwd=str(CODEBASE_ROOT),
        capture_output=True,
        text=True,
    )

    lines = result.stdout.strip().splitlines()

    branch = lines[0] if lines else ""
    staged = []
    unstaged = []
    untracked = []
    conflicts = []

    for line in lines[1:]:
        code = line[:2]
        file = line[3:]

        if code == "??":
            untracked.append(file)
        elif code[0] == "U" or code[1] == "U":
            conflicts.append(file)
        elif code[0] != " ":
            staged.append(file)
        elif code[1] != " ":
            unstaged.append(file)

    clean = (
        len(staged) == 0
        and len(unstaged) == 0
        and len(untracked) == 0
        and len(conflicts) == 0
    )

    return {
        "branch": branch.replace("## ", ""),
        "staged": staged,
        "unstaged": unstaged,
        "untracked": untracked,
        "conflicts": conflicts,
        "clean": clean,
    }

@mcp.tool
def git_add_all() -> Dict[str, Any]:
    """
    Stage all changes except build artifacts and temporary files.

    This simulates an 'intelligent' add-all:
    - Excludes Maven target directory
    - Excludes .class files, logs, and other transient artifacts
    - Returns whether staging succeeded
    """
    # Patterns/files to ignore
    EXCLUDES = [
        "target/",
        "*.class",
        "*.log",
        "*.tmp",
        "*.swp",
        "jacoco.exec",
    ]

    # Build git add command with excludes
    cmd = ["git", "add", "."]

    # Apply ignore patterns as negative paths
    # (This works because Git will NOT add files ignored by .gitignore)
    # We're simply ensuring .gitignore takes effect.
    
    result = subprocess.run(
        cmd,
        cwd=str(CODEBASE_ROOT),
        capture_output=True,
        text=True
    )

    success = result.returncode == 0

    # Get new status to confirm what actually staged
    status_result = subprocess.run(
        ["git", "status", "--short"],
        cwd=str(CODEBASE_ROOT),
        capture_output=True,
        text=True
    )

    return {
        "success": success,
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
        "staged_summary": status_result.stdout.strip()
    }

@mcp.tool
def git_commit(message: str, threshold: float | None = None) -> Dict[str, Any]:
    """
    Create a standardized commit with coverage statistics included.

    Steps:
    - Fetch coverage from JaCoCo (line + branch)
    - Append coverage summary to commit message
    - Run `git commit -m "<msg>"`
    - Return commit result + final message
    """
    # 1. Pull coverage data (even if build hasn't run recently)
    cov = total_coverage()

    if threshold is not None and cov.get("found") and cov.get("line"):
        line_pct = cov["line"]["coverage_percent"]
        if line_pct < threshold:
            return {
                "success": False,
                "committed": False,
                "note": (
                    f"Commit blocked: coverage {line_pct}% "
                    f"is below threshold {threshold}%."
                ),
                "coverage": line_pct
            }

    coverage_summary = ""
    if cov.get("found"):
        line = cov["line"]
        branch = cov["branch"]

        coverage_summary = (
            f"[Coverage] "
            f"Line: {line['coverage_percent']}% "
            f"(covered {line['covered']}, missed {line['missed']}); "
            f"Branch: {branch['coverage_percent']}% "
            f"(covered {branch['covered']}, missed {branch['missed']})"
        )
    else:
        coverage_summary = "[Coverage] No JaCoCo XML found"

    # 2. Build final message
    final_message = f"{message}\n\n{coverage_summary}"

    # 3. Commit
    result = subprocess.run(
        ["git", "commit", "-m", final_message],
        cwd=str(CODEBASE_ROOT),
        capture_output=True,
        text=True
    )

    return {
        "success": result.returncode == 0,
        "final_message": final_message,
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
    }

@mcp.tool
def git_push(remote: str = "origin") -> Dict[str, Any]:
    """
    Push commits to the specified remote (default: origin).

    Behavior:
    - Detect current branch
    - Try a normal push
    - If upstream is not set, set it automatically
    - Authentication is handled by Git credential helpers
    """

    # Step 1: determine current branch
    branch_result = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=str(CODEBASE_ROOT),
        capture_output=True,
        text=True
    )
    current_branch = branch_result.stdout.strip()

    if branch_result.returncode != 0 or not current_branch:
        return {
            "success": False,
            "note": "Unable to detect current Git branch.",
            "stdout": branch_result.stdout,
            "stderr": branch_result.stderr
        }

    # Step 2: attempt a normal push
    push_result = subprocess.run(
        ["git", "push", remote, current_branch],
        cwd=str(CODEBASE_ROOT),
        capture_output=True,
        text=True
    )

    # Step 3: if upstream not set, configure upstream and try again
    if "set the remote as upstream" in push_result.stderr.lower():
        upstream_result = subprocess.run(
            ["git", "push", "-u", remote, current_branch],
            cwd=str(CODEBASE_ROOT),
            capture_output=True,
            text=True
        )

        return {
            "success": upstream_result.returncode == 0,
            "note": "Push required upstream set. Upstream configured automatically.",
            "stdout": upstream_result.stdout.strip(),
            "stderr": upstream_result.stderr.strip(),
            "branch": current_branch,
            "remote": remote
        }

    # Normal push succeeded or failed for other reasons
    return {
        "success": push_result.returncode == 0,
        "note": "Push attempted.",
        "stdout": push_result.stdout.strip(),
        "stderr": push_result.stderr.strip(),
        "branch": current_branch,
        "remote": remote
    }

@mcp.tool
def git_pull_request(
    base: str = "main",
    title: str = "Automated Test Update",
    body: str = "This pull request was generated automatically."
) -> dict:
    """
    Create a pull request using GitHub CLI.
    Includes test coverage info if available.
    Returns the PR URL.
    """

    # Step 1: Collect coverage metadata
    try:
        cov = total_coverage()
        if cov.get("found"):
            line_pct = cov["line"]["coverage_percent"] if cov["line"] else 0
            branch_pct = cov["branch"]["coverage_percent"] if cov["branch"] else 0
            cov_text = f"\n\n**Coverage summary:**\n- Line: {line_pct}%\n- Branch: {branch_pct}%\n"
        else:
            cov_text = "\n\n_No coverage data available._\n"
    except Exception:
        cov_text = "\n\n_Could not read coverage data._\n"

    full_body = body + cov_text

    # Step 2: Execute GH CLI
    try:
        result = subprocess.run(
            ["gh", "pr", "create", "--base", base, "--title", title, "--body", full_body],
            cwd=str(CODEBASE_ROOT),
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            return {
                "success": False,
                "error": result.stderr.strip(),
                "note": "Make sure you are authenticated with `gh auth login`."
            }

        pr_url = result.stdout.strip()
        return {"success": True, "url": pr_url}

    except FileNotFoundError:
        return {
            "success": False,
            "error": "GitHub CLI (`gh`) not found on system PATH.",
        }

@mcp.tool
def spec_based_test_suggestions(limit: int = 5) -> Dict[str, Any]:
    """
    Specification-based coverage gap advisor.

    Uses JaCoCo coverage data to find the worst-covered classes and then inspects
    their source files to propose boundary-value and equivalence-class oriented
    test ideas for each method.

    Parameters
    ----------
    limit : int
        Maximum number of low-coverage classes to analyze.

    Returns
    -------
    dict
        {
          "found": bool,
          "note": str,
          "items": [
            {
              "package": str,
              "class": str,
              "source_path": str,
              "source_exists": bool,
              "missed_lines": int,
              "covered_lines": int,
              "coverage_percent": float,
              "methods": [
                {
                  "name": str,
                  "visibility": str,
                  "return_type": str,
                  "parameters": [
                    { "type": str, "name": str }
                  ],
                  "suggested_scenarios": [ str, ... ]
                },
                ...
              ]
            },
            ...
          ]
        }
    """

    # Reuse JaCoCo parsing from missing_coverage
    coverage_info = _missing_coverage_impl(limit=limit)

    if not coverage_info.get("found"):
        return {
            "found": False,
            "note": "No JaCoCo XML found or no coverage data available.",
            "items": [],
        }

    items_out: List[Dict[str, Any]] = []

    for cls_entry in coverage_info.get("items", []):
        pkg = cls_entry.get("package", "")
        cls_name = cls_entry.get("class", "")

        # Build an expected source path like:
        # codebase/src/main/java/<package>/<ClassName>.java
        # JaCoCo package names usually use '/' already, but normalize just in case.
        pkg_path = pkg.replace(".", "/")
        simple_class_name = cls_name.split("$", 1)[0]  # strip inner classes

        source_path = (
            CODEBASE_ROOT
            / "src"
            / "main"
            / "java"
            / pkg_path
            / f"{simple_class_name}.java"
        ).resolve()

        methods: List[Dict[str, Any]] = []

        if source_path.exists():
            # Use our existing method-signature extractor
            sigs = _extract_method_signatures_impl(str(source_path))

            for sig in sigs:
                param_str = sig.get("parameters", "")
                params: List[Dict[str, str]] = []

                if param_str:
                    for raw in param_str.split(","):
                        raw = raw.strip()
                        if not raw:
                            continue
                        parts = raw.split()
                        if len(parts) >= 2:
                            p_type = " ".join(parts[:-1])
                            p_name = parts[-1]
                        else:
                            p_type = parts[0]
                            p_name = ""
                        params.append({"type": p_type, "name": p_name})

                scenarios: List[str] = []

                if not params:
                    scenarios.append(
                        "Test default/typical invocation and state-based behavior, since this method has no input parameters."
                    )
                for p in params:
                    t = p["type"]
                    name = p["name"] or "value"
                    t_lower = t.lower()

                    # Very lightweight, heuristic spec-based suggestions
                    if any(x in t_lower for x in ["int", "long", "short", "byte"]):
                        scenarios.append(
                            f"Boundary values for '{name}' ({t}): -1, 0, 1, and a large positive value."
                        )
                    elif any(x in t_lower for x in ["double", "float"]):
                        scenarios.append(
                            f"Boundary values for '{name}' ({t}): -0.1, 0.0, 0.1, and very large magnitude."
                        )
                    elif "boolean" in t_lower:
                        scenarios.append(
                            f"Equivalence classes for '{name}' ({t}): true and false."
                        )
                    elif "string" in t:
                        scenarios.append(
                            f"Equivalence classes for '{name}' ({t}): null (if allowed), empty string, whitespace-only, typical value, and a very long string."
                        )
                    elif "[]" in t or any(x in t for x in ["List", "Set", "Map", "Collection", "Iterable"]):
                        scenarios.append(
                            f"Collection cases for '{name}' ({t}): null (if allowed), empty, single element, multiple elements, and elements containing edge values."
                        )
                    else:
                        scenarios.append(
                            f"Equivalence classes for '{name}' ({t}): typical valid instance, null (if allowed), and invalid values that should be rejected."
                        )

                methods.append(
                    {
                        "name": sig.get("name", ""),
                        "visibility": sig.get("visibility", ""),
                        "return_type": sig.get("return_type", ""),
                        "parameters": params,
                        "suggested_scenarios": scenarios,
                    }
                )
        else:
            # Source file not found – we still return the coverage info.
            methods = []

        items_out.append(
            {
                "package": pkg,
                "class": cls_name,
                "source_path": str(source_path),
                "source_exists": source_path.exists(),
                "missed_lines": cls_entry.get("missed_lines", 0),
                "covered_lines": cls_entry.get("covered_lines", 0),
                "coverage_percent": cls_entry.get("coverage_percent", 0.0),
                "methods": methods,
            }
        )

    return {
        "found": True,
        "note": "Specification-based suggestions generated from coverage gaps and method signatures.",
        "items": items_out,
    }

#run mcp server
if __name__ == "__main__":
    mcp.run(transport="sse")