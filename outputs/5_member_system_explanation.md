# ECHO 5-Member System Tool & Architecture Explanation

## Overview
The ECHO project is organized around a 5-member team structure, each responsible for a specific component of the engine-to-detector-to-fix-to-benchmark pipeline. This document explains both the team roles and how they function as a distributed tool architecture.

## Team Member Roles (Current)

### Member 1: Parser & Step Runner
- **Responsibility:** Core query processing
- **Components:** `sqlglot` parser (`Engine/parser/parser.py`) and DuckDB runner (`Engine/runner/runner.py`)
- **Function:** Splits SQL into execution steps, runs each step in isolated DuckDB sandboxes, counts rows and aggregates
- **Tool Aspect:** Provides the "execution engine" that processes queries safely and deterministically

### Member 2: Detectors & Benchmark
- **Responsibility:** Anomaly detection and quality measurement
- **Components:** Rule-based detectors (`Engine/detectors/*`) and benchmark framework (`benchmark/`)
- **Function:** Identifies fan-out, inflated totals, lost rows, null join keys, key type mismatches using deterministic rules
- **Tool Aspect:** Implements the "detection layer" with measurable, repeatable bug identification

### Member 3: Explainer & Fix Proof
- **Responsibility:** Explanation and verification
- **Components:** LLM explainer and fix generator (`Engine/explainer/` and `Engine/fixer/repair.py`)
- **Function:** Writes plain-language explanations from engine facts, proposes fixes, and runs verification on fresh sandboxes
- **Tool Aspect:** Provides the "interpretation and validation layer" that proves fixes work before/after

### Member 4: Data & Storage
- **Responsibility:** Persistence and data management
- **Components:** PostgreSQL schema (`db/`), dbt models (`echo_dbt/`), and data generation (`data/`)
- **Function:** Stores cases, results, and benchmark data; builds bronze/silver/gold data layers
- **Tool Aspect:** Manages the "data persistence layer" ensuring findings are saved and analyzed over time

### Member 5: API, Dashboard & CI/CD
- **Responsibility:** User interface and automation
- **Components:** FastAPI (`api/`), Streamlit dashboard (`dashboard/`), GitHub Actions (`.github/workflows/`)
- **Function:** Serves investigation results, displays step traces, and enforces quality gates that block regressions
- **Tool Aspect:** Provides the "interface and control layer" making the system usable and maintaining quality

## Distributed Architecture Benefits

### 1. Parallel Development
Each member can work independently on their component without blocking others. Parser changes don't require dashboard updates immediately.

### 2. Clear Ownership
When a bug occurs in detection, it's immediately clear which member owns the fix. If the benchmark shows degradation, the detector owner is responsible.

### 3. Testability
Each component has isolated tests and can be verified independently. The CI/CD gate validates the entire system but each member can run their own subset.

### 4. Scalability
New bug types can be added as new detectors by Member 2 without changing the core engine. New UI features can be added by Member 5 without affecting the data layer.

## How It Works as a Tool

The 5-member system functions like a production line:
1. **Input (Member 1):** SQL query enters the parser
2. **Process (Member 2):** Detectors find anomalies
3. **Analyze (Member 3):** LLM explains and proposes fix
4. **Store (Member 4):** Results saved to database
5. **Output (Member 5):** User sees results and quality is enforced

Each member exposes a simple interface:
- Member 1: `split_query(sql)` and `run_steps(steps, data)`
- Member 2: `detect(trace)` returning bug type and step
- Member 3: `explain(finding)` and `verify(fixed_sql)`
- Member 4: `save_case(case_data)` and `get_benchmark()`
- Member 5: `investigate(query)` and `get_scoreboard()`

This separation makes the system maintainable, testable, and allows different team members to specialize in their domain expertise while maintaining a unified product experience.