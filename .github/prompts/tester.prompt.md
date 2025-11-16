---
mode: "agent"
model: "gpt-5-mini"
tools: ["m-mcp-project/*"]
description: "Final project that runs Maven tests, reads JaCoCo XML, finds missing coverage, and generates new JUnit tests."
---

## Follow the instructions below

Your job is to maximize code coverage for the Java project inside the `codebase/` folder using an iterative loop:

1. Run `mvn test` in the codebase.
2. Read the JaCoCo XML report at:
   `codebase/target/site/jacoco/jacoco.xml`
3. Parse the XML and extract:
   - classes with missing line/branch coverage
   - which lines/methods are missed
4. Generate new or updated JUnit tests targeting uncovered code.  
   Save them into:  
   `codebase/src/test/java/`
5. Re-run `mvn test` to check improvements.
6. Repeat until:
   - coverage stops increasing, or
   - all coverage is complete, or
   - test failures occur (fix them).

Always keep code compilable and tests clean.
