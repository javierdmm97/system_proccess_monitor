"""15 fictitious KB articles for the System Process Monitor knowledge base."""

KB_ARTICLES: list[dict[str, str]] = [
    {
        "id": "kb-001",
        "title": "High CPU Usage Investigation",
        "content": (
            "When overall CPU utilization exceeds 80%, investigate the top"
            " processes. Run task manager or top to identify the offending"
            " process. Check if the process is a legitimate application under"
            " load or a runaway thread. Use CPU affinity to restrict"
            " high-priority tasks to dedicated cores. Consider process priority"
            " tuning with SetPriorityClass on Windows. Look for tight loops,"
            " infinite recursion, or missing sleep calls in custom applications."
        ),
    },
    {
        "id": "kb-002",
        "title": "Memory Pressure and RAM Exhaustion",
        "content": (
            "High RAM usage (>90%) leads to page faults and excessive paging,"
            " causing significant slowdowns. Identify memory-hungry processes"
            " via their RAM bytes consumption. On Windows, use the Working Set"
            " metric rather than Commit Charge for a true picture. Increase"
            " virtual memory (page file) as a short-term fix. Long-term:"
            " identify memory leaks using memory profilers, upgrade physical"
            " RAM, or reduce the number of concurrent services. Monitor handles"
            " and GDI objects for handle leaks."
        ),
    },
    {
        "id": "kb-003",
        "title": "Interrupt Storm Diagnosis",
        "content": (
            "A sudden spike in hardware interrupts (IRQs/s > 50,000) typically"
            " indicates a misbehaving driver or hardware device. Use Xperf or"
            " WPR on Windows to identify which device is generating the"
            " interrupt storm. Common culprits: network adapters in promiscuous"
            " mode, faulty USB devices, misconfigured ACPI firmware. Disabling"
            " the suspect device will confirm the root cause. Update or roll"
            " back the offending driver. Check BIOS/UEFI for firmware updates."
        ),
    },
    {
        "id": "kb-004",
        "title": "Context Switch Overhead Optimization",
        "content": (
            "Excessive context switches (>100,000/s) indicate too many threads"
            " competing for CPU time, causing the scheduler to thrash. Reduce"
            " the number of active threads by using thread pools or async I/O."
            " On Windows, use ETW traces to identify which processes cause the"
            " most switches. Consider consolidating microservices running on the"
            " same machine. CPU affinity can help reduce cross-NUMA context"
            " switches. Review lock contention patterns in multi-threaded code."
        ),
    },
    {
        "id": "kb-005",
        "title": "IO Wait Reduction Strategies",
        "content": (
            "High IO wait (>20%) means CPU cores are stalled waiting for disk"
            " operations. Replace spinning hard drives with SSDs to dramatically"
            " reduce latency. Enable write-back caching on RAID controllers. Use"
            " asynchronous I/O patterns instead of synchronous blocking reads."
            " Consider memory-mapped files for random access workloads. On"
            " Windows, check StorPort and disk queue lengths in Performance"
            " Monitor. SQLite workloads benefit from WAL mode and larger page"
            " sizes."
        ),
    },
    {
        "id": "kb-006",
        "title": "Process CPU Throttling Techniques",
        "content": (
            "To prevent a single process from monopolizing the CPU, use Job"
            " Objects on Windows to cap CPU usage at a percentage."
            " SetPriorityClass with IDLE_PRIORITY_CLASS reduces scheduling"
            " preference. Rate-limit compute-intensive tasks by inserting"
            " deliberate sleep(1ms) calls in hot loops. For batch jobs, schedule"
            " them during off-peak hours using Task Scheduler. Linux cgroups"
            " offer fine-grained CPU quota limits that can be emulated via"
            " Docker on Windows."
        ),
    },
    {
        "id": "kb-007",
        "title": "Windows CPU Affinity and NUMA Tuning",
        "content": (
            "On multi-socket systems, NUMA (Non-Uniform Memory Access) effects"
            " can degrade performance when a thread accesses memory on a remote"
            " node. Use SetThreadAffinityMask to pin performance-critical"
            " threads to a single NUMA node. The Windows scheduler auto-balances"
            " across NUMA nodes by default, but explicit affinity prevents"
            " cross-node memory accesses. Monitor NUMA page faults in"
            " Performance Monitor. SQL Server has built-in NUMA awareness;"
            " ensure MAXDOP is set per NUMA node count."
        ),
    },
    {
        "id": "kb-008",
        "title": "CPU Cache Miss Analysis",
        "content": (
            "L1/L2 cache misses significantly degrade throughput in"
            " data-intensive applications. Use Intel VTune or AMD uProf to"
            " profile cache miss rates. Common causes: pointer-chasing data"
            " structures (linked lists, trees), large data sets that exceed"
            " cache capacity, false sharing in multi-threaded code. Mitigations:"
            " use contiguous arrays instead of linked structures, pad hot fields"
            " to cache line boundaries (64 bytes), and group frequently accessed"
            " data together (struct-of-arrays vs array-of-structs)."
        ),
    },
    {
        "id": "kb-009",
        "title": "System Call and Kernel Transition Overhead",
        "content": (
            "High kernel CPU usage (>30% of total) often means excessive system"
            " calls. Each user-to-kernel transition costs ~100ns on modern"
            " hardware. Profile with ETW or perf to count syscall frequency."
            " Batching I/O operations reduces syscall count dramatically. On"
            " Windows, avoid GetSystemTimeAsFileTime in tight loops; prefer"
            " QueryUnbiasedInterruptTime. Use vectored I/O (ReadFileScatter) to"
            " consolidate multiple small reads into a single syscall."
        ),
    },
    {
        "id": "kb-010",
        "title": "DPC and Deferred Procedure Call Issues",
        "content": (
            "Deferred Procedure Calls (DPCs) run at high interrupt request level"
            " (IRQL) and can cause system latency spikes. Use LatencyMon on"
            " Windows to measure DPC latency. High DPC times (>500 µs) indicate"
            " driver problems, often in network or audio drivers. Update or"
            " replace the offending driver. Disable power management features"
            " like C-state depth in BIOS if latency requirements are tight. HPET"
            " (High Precision Event Timer) can improve timer resolution but may"
            " increase DPC frequency."
        ),
    },
    {
        "id": "kb-011",
        "title": "Hyper-Threading Performance Considerations",
        "content": (
            "SMT (Simultaneous Multi-Threading / Hyper-Threading) doubles"
            " logical core count but shares physical execution units. For"
            " CPU-bound workloads, HT adds 20-30% throughput but adds"
            " complexity. For security-sensitive workloads, consider disabling"
            " HT to mitigate Spectre/MDS side-channel attacks. In the heatmap,"
            " odd/even core pairs share physical resources; if adjacent cores"
            " both show 100%, the physical core is truly saturated. Disable HT"
            " in BIOS to confirm if contention between logical siblings is the"
            " issue."
        ),
    },
    {
        "id": "kb-012",
        "title": "Power Management CPU Frequency Throttling",
        "content": (
            "Windows power plans directly affect CPU frequency. The 'Balanced'"
            " plan allows the CPU to run at reduced frequency under light load"
            " and may throttle under sustained workloads. Switch to 'High"
            " Performance' for servers or latency-critical apps. Verify actual"
            " frequency via HWiNFO64 or PowerShell Get-Counter"
            " '\\\\Processor Information(*)\\\\% Processor Performance'. Turbo"
            " Boost requires adequate cooling; thermal throttling (TJ Max) is"
            " silent and causes erratic performance. Check thermals before"
            " tuning software."
        ),
    },
    {
        "id": "kb-013",
        "title": "Antivirus Real-Time Scanning Impact",
        "content": (
            "Antivirus real-time protection can consume 5-30% CPU on busy file"
            " servers and CI/CD build machines. Identify AV-related processes"
            " (MsMpEng.exe for Windows Defender) in the top processes list."
            " Configure exclusions for high-churn directories: build output"
            " folders, temp dirs, log directories, and database files (.mdf,"
            " .ldf, .db). Scheduled full scans should run during off-peak"
            " hours. On Windows Server, use Windows Security Center policies to"
            " configure scan exclusions via Group Policy."
        ),
    },
    {
        "id": "kb-014",
        "title": "Windows Update Background Resource Consumption",
        "content": (
            "Windows Update (WaaS) and related components (TiWorker.exe,"
            " svchost for wuauserv) can unexpectedly spike CPU and disk during"
            " download and install phases. Monitor for sustained TiWorker.exe"
            " CPU usage in the top processes widget. Configure Active Hours in"
            " Windows Settings to prevent restarts during business hours. On"
            " servers, use WSUS or SCCM for controlled deployment. The Delivery"
            " Optimization service (DoSvc) also consumes bandwidth; restrict it"
            " via Group Policy to prevent P2P update distribution."
        ),
    },
    {
        "id": "kb-015",
        "title": "Analyzing CPU Peaks and Burst Workloads",
        "content": (
            "The CPU Peaks tracker records moments when CPU utilization exceeded"
            " the configured threshold. A pattern of short (< 1s) peaks suggests"
            " bursty workloads like request handling or timer callbacks. Long"
            " peaks (> 30s) indicate CPU-bound batch work or runaway processes."
            " Correlate peak timestamps with the Windows Event Log section to"
            " identify application errors, service starts, or update activity."
            " Use the time interval selector to zoom into a peak period on the"
            " CPU chart for detailed breakdown by user/system/iowait."
        ),
    },
]
