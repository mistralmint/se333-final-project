Matthew Muriel

# Final Project: Automated Test Generation & Coverage Agent (MCP)

This project uses a Model Context Protocol (MCP) agent, which automates software testing workflows for a Java project with Maven.

The agent integrates with custom MCP tools for uses such as running tests, reading coverage from JaCoCo, identifying gaps in coverage, generating JUnit tests, and generating fixes for failing tests.

Additionally, it makes use of a custom MCP tool to extend functionality. It is a specification-based Coverage Gap Advisor, which generates scenario-based ideas for tests by using boundary values and equivalence class analysis.

### Project Layout

---

```text
final-project/
| codebase/
  | pom.xml
  | src/main/java/...
  | src/test/java/...
  | target/jacoco.xml
| .github/prompts/
  | tester.prompt.md
| README.md
| report/
| demo/
| docs/
| mcp-server/
  | server.py
```

The MCP server sees `codebase/` as a sibling directory of `mcp-server/`, as shown above. Later, `CODEBASE_ROOT` is also computed in `server.py` from this layout.

## Installation & Configuration Guide

To install, configure, and run the MCP server + agent, follow these steps. A machine with **Python**, **Java**, and **Maven** installed is expected.

**1. Clone the repository (if desired)**

```text
git clone https://github.com/mistralmint/se333-final-project.git
cd final-project
```

**2. Check the project structure**  
Make sure the structure looks like

```text
final-project/
  codebase/
  mcp-server/
  .github/prompts/
  ...
```

If you move directories around, update `CODEBASE_ROOT` in `mcp-server/server.py`.

**3. Set up a Python virtual environment**  
Setup commands inside `final-project/mcp-server`

```text
cd mcp-server
python -m venv .venv
```

then to activate,  
macOS / Linux

```text
source .venv/bin/activate
```

Windows

```text
.venv\Scripts\activate
```

**4. Install Python Dependencies**  
Since this project uses **fastmcp** as the framework for the MCP server

```text
pip install fastmcp
```

**5. Ensure Java & Maven are installed**  
The agent uses `mvn test` to run test inside `codebase/`
And, JaCoCo (`target/jacoco.xml`) is already produced by the Maven `codebase/pom.xml` file  
To check Maven:

```text
mvn -v
```

> The MCP server uses `shutil.which("mvn")` to find the Maven executable, so as long as `mvn` is on your PATH, `run_maven_tests` in `server.py` will work.

Also, you may want to run from the `codebase/` directory:

```text
cd ../codebase
mvn test
```

May generate an initial `target/jacoco.xml` to be read later.

**6. Start the MCP server**  
Make sure you are inside `mcp-server/` with the virtual environment activated.

```text
python server.py
```

You should see a log message from fastmcp showing the server is running, with something like

```text
http://127.0.0.1:8000
```

Leave this terminal open while using tools.

**7. Connect the MCP to VS Code agent (through `mcp.json`)**

Press `CTRL+SHIFT+P` and search for `MCP: Add Server`. Paste your MCP server URL (`http://`)
and ensure it is named `m-mcp-project`. Press Enter.

In your AI chatbox (VS Code Chat view), click on Tools. Make sure that there is a checkmark next to the `m-mcp-project`.

To use your server in ChatGPT / your AI chat agent (Model Context Protocol), you must register it in your
`mcp.json` file.  
In your VS Code MCP extension, make sure your `mcp.json` includes:

```text
{
  "servers": {
    "m-mcp-project": {
      "url": "http://127.0.0.1:8000/sse",
      "type": "http"
    }
  }
}
```

If the MCP server is running on a different port, replace the url.  
The `mcp.json` may already also include other MCP servers, so it may look like this (example Playwright)

```text
{
  "servers": {
    "playwright": {
      "command": "npx",
      "args": ["@playwright/mcp@latest"],
      "type": "stdio"
    },
    "m-mcp-project": {
      "url": "http://127.0.0.1:8000/sse",
      "type": "http"
    }
  },
  "inputs": []
}
```

Additionally, to **restart MCP server for the agent**

Once `mcp.json` is updated and `python server.py` is running, in the same file...  
You should see your server listed as

```text
m-mcp-project  ✓ Running  |  Stop  |  Restart
```

Click **Restart** to reconnect to the running server. You must do this whenever you restart
the MCP server locally.

**8. To run the main agent...**  
After the MCP server is added and working within VS Code chat, open your new conversation
and send something like `run #m-mcp-agent` to run any tool from there.

Additionally, you would want to send something like `run #tester.prompt.md` to define the Test Iteration Agent
that will load and run all the tools specified in the file `.github/prompts/tester.prompt.md`.

Optionally and recommended, you can enable **auto-approve** in Chat Settings (CTRL+SHIFT+P) so the agent
can call tools like `run_maven_tests` and `total_coverage` without asking for confirmation every time.

## MCP Tool / API Documentation

All MCP tools are defined in `mcp-server/server.py` and can be seen under MCP server's tool namespace.

**1. Basic utility**  
`add(a: int, b: int) -> int`

- **Description**: Simple test function that verifies the server is working
- **Inputs**: Two integers, `a` and `b`
- **Output**: Integer sum of `a+b`
- **Usage example** : `add(2,3)` -> `5`

**2. Source inspection, test generation**  
`list_java_files(subdir: str = "src") -> list[str]`

- **Description**: Lists all `.java` files under a subdirectory of Maven project
- **Inputs**:
  - `subdir` is a relative path in `codebase/` (like `src/main/java`)
- **Output**: List of file paths to Java source files

`extract_method_signatures(java_file: str) -> list[object]`

- **Description**: Uses regex to extract method signatures from a Java file
- **Inputs**:
  - `java_file` is a path to a `.java` file
- **Output**: List of objects that have

  - visibility
  - return_type
  - name
  - parameters

`generate_junit_test_skeleton(class_name: str, method_names: list[str]) -> str`

- **Description**: Generates a JUnit 4 test class skeleton for a class
- **Inputs**:
  - `class_name` is a simple class name
  - `method_names` is a list of method names to generate `@Test` for
- **Output**: Java source code string for `<class_name>Test` with TODO sections inside

**3. Maven & JaCoCo coverage tools**  
`run_maven_tests() -> object`

- **Description**: Runs `mvn test` inside `codebase/` and returns a summary
- **Behavior**:
  - Uses `_get_maven_command()` to locate `mvn`
  - Executes the Maven project tests
- **Output**:
  - `exit_code` is the Maven exit code
  - `tests_line` is the tests summary line
  - `build_status` tells whether build was a success
  - `output_tail` is the last 40 or so lines of Maven output for debugging
- **Error case** : If Maven is not found, then returns `exit_code` of -1 and an `output_tail` rather than crashing

`find_jacoco_path() -> object`

- **Description**: Finds the most recent `jacoco.xml` in `codebase/target`
- **Output**:

  - `found` is either true or false
  - `path` is a string path to `jacoco.xml`
  - `note` is for human-readable

`total_coverage(jacoco_xml_path: str | None = None) -> object`

- **Description**: Computes overall line and branch coverage from JaCoCo report
- **Inputs**:
  - `jacoco_xml_path` is an optional explicit path; otherwise uses `find_jacoco_path`
- **Output**:

  - `found` is whether file was found
  - `path` is the XML file path
  - `line` can be covered, missed, coverage_percent or null
  - `branch` follows the same as `line`

`missing_coverage(jacoco_xml_path: str | None = None, limit: int = 20) -> object`

- **Description**: Lists classes with missed line coverage according to JaCoCo
- **Inputs**:
  - `jacoco_xml_path` is an optional path; otherwise uses latest report
  - `limit` is max number of classes to return, sorted by missed lines
- **Output**:
  - `found` is whether coverage data is available
  - `path` is the XML file path
  - `items` is a list of classes with
    - `package`, `class`, `missed_lines`, `covered_lines`
    - `coverage_percent`
    - `recommendation`

**4. Git workflow tools (optional)**  
These tools assume `codebase/` is a Git repository with Git installed and configured.

`git_status() -> object`

- **Description**: Returns a snapshot of the Git directory
- **Output**:
  - `branch` is the name of the current branch
  - `staged`, `unstaged`, `untracked`, `conflicts` groups the list of files
  - `clean` indicates whether the tree is clean

`git_add_all() -> object`

- **Description**: Stages all changes, taking into account `.gitignore` to skip parts of the build
- **Output**:
  - `success` shows whether `git add .` succeeded
  - `stdout`, `stderr`
  - `staged_summary` shows output of `git status --short`

`git_commit(message: str, threshold: float | None = None) -> object`

- **Description**: Creates a commit with optional coverage
- **Inputs**:
  - `message` is commit message written by human
  - `threshold` is minimum line coverage % required to allow the commit
- **Behavior**:
  - Calls `total_coverage()` to compute the coverage
  - If `threshold` is set and coverage doesn't meet it, the commit is blocked
  - Adds coverage summary to the commit message body
- **Output**:
  - `success` shows whether `git commit` succeeded
  - `final_message` is the full commit message used
  - `stdout`, `stderr`

`git_push(remote: str = "origin") -> object`

- **Description**: Pushes current branch to remote Github
- **Inputs**:
  - `remote`, like `"origin"`
- **Behavior**: Tries to push normally, and sets upstream with `-u` if not set
- **Output**: `success`, `note`, `stdout`, `stderr`, `branch`, `remote`

`git_pull_request(base: str = "main", title: str, body: str) -> object`

- **Description**: Uses `gh` to open a pull request, giving coverage info in the body.
- **Inputs**:
  - `base` is the base branch name (often `"main"`)
  - `title`, `body`
- **Output**:
  - success looks like `{ success: true, url: "<PR URL>" }`
  - failure looks like `{ success: false, error: "...", note: "gh auth login ..." }`

**5. Specification-Based Coverage Gap Advisor**  
Extra tool.

- **Description**: This combines coverage data with method signatures to generate test ideas for classes  
  with the worst coverage.
- **Inputs**:
  - `limit` is the number of low-coverage classes to analyze
- **Output**:
  - `found` tells whether coverage data was available
  - `note` is a summary
  - `items` is the list of classes, which each have
    - `package`, `class`, `source_path`, `source_exists`
    - `missed_lines`, `covered_lines`, `coverage_percent`
    - `methods`, and for each method it has - `name`, `visibility`, `return_type`, `parameters` - `suggested_scenarios`, which write out suggestions like - boundary values for number parameters - null or empty or long strings for `String` - empty, single-element, and large collections - typical or invalid instances for an object's parameters  
      The agent uses this tool to target low-coverage areas to be targets for testing.

**How the Test Iteration Agent Works**  
The main instructions the agent behaves according to is defined in `.github/prompts/tester.prompt.md`.
For each run:

1. Calls `git_status` (when needed) and checks existing tests found in `codebase/src/java/`.
2. Runs `run_maven_tests` to execute `mvn test` and capture any failures.
3. Uses `find_jacoco_path`, `total_coverage`, and `missing_coverage` to read coverage from JaCoCo.
4. Calls `spec_based_test_suggestions` to generate test ideas for the worst covered classes.
5. Generates JUnit 4 test code in Java to improve coverage with existing tests.
6. When it has failures, it follows
   - Explains simply the failing test or method
   - Proposes minimal fixes in Java
   - Asks to rerun `run_maven_tests` after applying changes
7. It can optionally use the Git tools (`git_add_all`, `git_commit`, `git_push`, `git_pull_request`)
   if explicitly asked for.  
   NOTE: The agent **does not directly edit files**. Instead, it proposes fixes and tests in code
   for the developer to review and add themself.

## Troubleshooting / FAQ

1. **`run_maven_tests` returns `exit_code = -1` or "Could not find 'mvn' on PATH"**

   - Make sure Maven is installed, with `mvn` available in your terminal

   ```text
   mvn -v
   ```

   - If it works in your shell but not the MCP server:
     - Make sure you started `python server.py` from a terminal that has `mvn` on the PATH.
     - If you changed PATH, restart the MCP server so it picks it up

2. **Coverage tools say `found: false` or “No jacoco.xml found under target/”**

   - Run tests once manually from `codebase/`

   ```text
   cd codebase
   mvn test
   ```

   - Confirm that `target/jacoco.xml` exists.
   - Call `total_coverage` or `missing_coverage` again with the agent.
   - You may need to uncomment the `<testFailureIgnore>true</testFailureIgnore>` configuration
     found in the pom.xml file to generate the xml file yourself.

3. **The agent reports failing tests**  
   This is normal behavior. The agent is supposed to - Bring up the failing tests with `run_maven_tests.output_tail` - Explain the class or method that is failing - Propose minimal fixes in Java
   After reviewing and applying suggested fixes, rerun `mvn test` to confirm the build goes through.

4. **Git commands fail (`git status` / `git commit` / `git push`)**  
   This may be due to

- `codebase/` not being a Git repository
- No `origin` remote is configured
- No commits exist yet

If you need the Git automation and tools, initialize and configure Git inside `codebase/`

```text
cd codebase
git init
git remote add origin <your-remote-url>
```

5. **`git_pull_request` fails with "GitHub CLI ('gh') not found"**  
   If you want automatic pull request creation, make sure you have GitHub CLI installed

```text
gh auth login
```
