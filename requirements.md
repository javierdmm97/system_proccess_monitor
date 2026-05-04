# System Process Monitor

## Introduction

It is required to develop a "System Process Monitor" application, a local web application that monitors an operating system process in real-time, stores the history, and can potentially use an LLM AI agent to analyze bottlenecks, diagnose problems, and offer recommendations and solutions.

## Estimation

Estimated time for implementation: 1 to 2 hours.

## Requirements

- The application will be implemented to run on Windows.
- The application must be 100% functional. This requirement will be essential for its evaluation. An application that does not start or does not function correctly will be discarded.
- The development of the indicated features and functionalities may be done freely in any desired order. If any requested point could result in a development blocker, that point may be skipped, proceeding with any other point in the desired order.
- Visualization can be done using an application interface or a web server that allows its visualization through a web page accessible locally.
- It is recommended that the application auto-starts its own self-compiled and integrated interface or web server. It will also be permitted to rely on and freely use independent application web servers such as Node.
- All graphs and information must be in real-time.
- It is recommended to implement the code following the best practices of quality, standards, and security.
- Monitoring just a single process will be sufficient for the valuation and evaluation of the application.
- For storage, any type of DB desired can also be freely chosen, such as: SQLite.
- The application may use administrator or sudo permissions on the machine where it runs in order to start.
- Avoid using monolithic blocks and unnecessary duplication.

## Valuation

Under no circumstances will the visual result of the implemented prototype be assessed. No visual aspect that may be missing or has been implemented as a vis ual improvement, such as styles, dark mode, components, etc., will be taken into account or evaluated.

The test does not seek the implementation of a perfect prototype, but rather that most functionalities are implemented through artificial intelligence generation and that a brief explanation of how it was developed and the system architecture can be provided later, as well as answering technical questions about possible improvements to the application.

## Main Objective

Implement an application in any programming language capable of:

- Showing the load every second or less of some main system process (Windows or Linux or MacOS) and displaying the % of process use/load.
- Being able to display in time intervals of 1m, 5m, 15m, 30m, 1h, 6h, 24h, 7d, 30d.
- Displaying an auto-refresh checkbox.
- Displaying at the top: DB Total CPU %, IRQs/s, Ctx Switches/s, Load Avg (1m), IO Wait %, DB Total RAM, Processes (R/D).
- Showing the constant interruptions caused by the process.
- Displaying the CPU Heatmap by Core in real-time showing the impact of a process's load and its threads on each core.
- Displaying a widget with CPU by Core/Thread (total % use).
- Displaying a widget with Interruptions & Context Switches /s.
- Displaying a widget with Global CPU (User/System/IOWait/SoftIRQ).
- Displaying a widget/list with the top 10 processes in real-time.
- Displaying a widget/list with the top 5 interruption sources.
- All metrics and comparisons must be made at all points in the code with respect to the total sum of the total load of the process counting all the load of all its threads, and never individually.
- The CPU load of a process must always be visualized with respect to 100%, and never exceed that 100% in any graph. In the code comparisons, that 100% must not be exceeded either, so that it is known how much the % of the global process load affects the current system load. (It does not matter if there are 3 overloaded cores exceeding 100%).
- Displaying the system load.
- Displaying the Top Causes of Interruptions and High Load (permanent summary).
- Displaying another additional section with the Synthesis report of the process's impact on the current system, where several blocks explain the reasons why it is originating those interruptions and causing slowness.
- Displaying another section with the total of Critical CPU Peaks and showing a 10-row list with the top 10 peaks of highest CPU use of that process, for example, that it has exceeded 3%.
- Displaying another additional section of recommended solutions.
- All graphs and information must be in real-time.
- Adding another section where system log information is displayed and correlated, such as Linux logs, or Windows logs or htop..., and achieving good monitoring of why the interruptions and constant CPU load originate.
- Adding a button to export a summary report of problems and solutions found to PDF.
- Displaying the total number of data samples collected.
- The application must save all information in real-time in a local DB, allowing the APP and DB to potentially store GBs of data locally.
- If the application restarts, it must continue displaying data from the start date, without being affected by the non-existence of data in a previous time chunk.

## Required Documentation

- The documentation can be generated in Spanish or English.
- Basic documentation must be added to the project: Readme.md indicating how to install and run the project.
- A super basic diagram of the main components of the application must be created, visualizing only the main parts and connections. It can be freely created in any diagram language and platform that can be imported and whose visualization works, such as: draw.io, Mermaid, Lucidchart, Excalidraw, Miro...

## Bonus Points

- The candidate's ability to organize the code in a clear, modular, and scalable way.
- The effective use of AI tools not only to generate code but to structure it correctly.
- Adding the basic `.gitignore` file to the project.
- Adding the `Dockerfile` to the project so the application can be run in Docker.
- Code implementation is carried out following the best practices of quality, standards, and security.
- Adding basic unit testing to the project with less than 20% coverage of the project code in the most critical parts, and all implemented tests working correctly.
- Integrating a chatbox so one can talk to an AI Assistant that explains the summary of what has happened in the system and recommends actions. It will be allowed to integrate an APIKey variable of any AI into the application's development, which can be configured from a `.env` file. In the event that the `.env` file or the AI APIKey does not exist, the application must continue to function without any problem.
- Developing an MCP server from an endpoint previously created in the application that returns any main information from what was previously implemented. The MCP can be freely implemented and compiled in the same application or developed in an independent application.

## Additional Bonus Points

- Adding an integration with an open source RAG system, and introducing fictitious data into the RAG system.
- Before the LLM AI assistant generates a recommendation, a call must be made consulting the RAG system, successfully returning the stored fictitious information in the final recommendation generated by the LLM AI.
