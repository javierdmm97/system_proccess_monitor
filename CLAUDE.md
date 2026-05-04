# CLAUDE.md

## Project Overview
This project is a "System Process Monitor" application. It is a local web application that monitors operating system processes in real-time, stores the history in a local SQLite database, and uses an LLM AI agent (via an MCP server and RAG) to analyze bottlenecks and offer solutions.

## Architecture & Tech Stack
- **Backend:** OS metric collection, MCP server, and LLM/RAG integration. 
- **Frontend:** Real-time web dashboard displaying intervals (1m to 30d), CPU heatmaps, and top processes.
- **Database:** Local SQLite database capable of storing gigabytes of real-time data.
- **Deployment:** The entire application must be containerized using Docker.

## Core Rules & AI Guidelines
When assisting with this project, you must adhere to the following:
1. **No Monoliths:** Avoid monolithic blocks and unnecessary code duplication.
2. **100% Relative Load:** All CPU load metrics and comparisons must be calculated relative to the total sum of the load of all its threads (never individually), and visualized with respect to 100% max. 
3. **Data Persistence:** If the app restarts, it must seamlessly continue displaying data from the start date without breaking.
4. **Testing Requirement:** We require unit testing with at least 20% coverage on the most critical parts of the application. 
5. **Fallback Safety:** If the `.env` file or AI API keys are missing, the core application must not crash and must continue to function.

## Available Agents and Skills
When working on specific tasks, use the custom instructions located in our `.claude/` directory:
- For database schemas: Read `.claude/skills/database-migrations/`
- For system design: Act as `.claude/agents/architect.md`
- For Docker configuration: Read `.claude/skills/docker-patterns/`
- For test writing: Use `.claude/skills/tdd-workflow/`
