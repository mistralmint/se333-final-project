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

To install, configure, and run the MCP server + agent, follow these steps. A machine with Python, Java, and Maven installed is expected.

**1. Clone the repository (if desired)**

```text
git clone <your repo>
cd final-project/mcp-server
```

**2. Set up a Python virtual environment**  
Setup commands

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

**3. Install Python Dependencies**  
Since this project uses fastmcp as the framework for the MCP server

```text
pip install fastmcp
```

**4. Ensure Java & Maven are installed**  
The agent uses mvn test to run test inside codebase/  
And, JaCoCo is already produced by the Maven pom.xml file  
To check Maven:

```text
mvn -v
```

**5. Start the MCP server**
Make sure you are inside mcp-server/

```text
python server.py
```
