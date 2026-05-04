/** Client-side PDF export using jsPDF. */

export function exportPDF() {
  const { jsPDF } = window.jspdf;
  const doc = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4" });

  doc.setFontSize(18);
  doc.setTextColor(30, 100, 200);
  doc.text("System Process Monitor — Report", 14, 18);

  doc.setFontSize(10);
  doc.setTextColor(100);
  doc.text(`Generated: ${new Date().toLocaleString()}`, 14, 25);

  // Metrics bar
  doc.setFontSize(12);
  doc.setTextColor(30);
  doc.text("Current Metrics", 14, 35);

  const metricsData = [
    ["Metric", "Value"],
    ["Total CPU %", document.getElementById("m-cpu-total")?.textContent || "—"],
    ["IRQs/s", document.getElementById("m-irqs")?.textContent || "—"],
    ["Ctx Switches/s", document.getElementById("m-ctx")?.textContent || "—"],
    ["Load Avg (1m)", document.getElementById("m-load")?.textContent || "—"],
    ["IO Wait %", document.getElementById("m-iowait")?.textContent || "—"],
    ["RAM Used", document.getElementById("m-ram")?.textContent || "—"],
    ["Processes (R/D)", document.getElementById("m-procs")?.textContent || "—"],
    ["Total Samples", document.getElementById("sample-count")?.textContent || "—"],
  ];

  doc.autoTable({ head: [metricsData[0]], body: metricsData.slice(1), startY: 40, theme: "grid", headStyles: { fillColor: [30, 100, 200] }, styles: { fontSize: 9 } });

  let y = doc.lastAutoTable.finalY + 10;

  // Synthesis summary
  const summary = document.getElementById("synthesis-summary")?.textContent;
  if (summary) {
    doc.setFontSize(12);
    doc.setTextColor(30);
    doc.text("Synthesis Report", 14, y);
    y += 5;
    doc.setFontSize(9);
    doc.setTextColor(60);
    const lines = doc.splitTextToSize(summary, 180);
    doc.text(lines, 14, y);
    y += lines.length * 4 + 6;
  }

  // Peaks
  const peaksRows = Array.from(document.querySelectorAll("#peaks-body tr")).map(tr =>
    Array.from(tr.querySelectorAll("td")).map(td => td.textContent)
  ).filter(r => r.length > 1);

  if (peaksRows.length) {
    doc.setFontSize(12);
    doc.setTextColor(30);
    doc.text("Critical CPU Peaks", 14, y);
    y += 5;
    doc.autoTable({
      head: [["#", "Time", "Peak CPU%", "Duration (s)", "Top Process"]],
      body: peaksRows,
      startY: y,
      theme: "striped",
      headStyles: { fillColor: [200, 50, 50] },
      styles: { fontSize: 9 },
    });
    y = doc.lastAutoTable.finalY + 10;
  }

  // Solutions
  const solutions = Array.from(document.querySelectorAll("#solutions-list li")).map(li => ({
    title: li.querySelector("strong")?.textContent || "",
    desc: li.querySelector("span")?.textContent || "",
  }));

  if (solutions.length) {
    if (y > 240) { doc.addPage(); y = 14; }
    doc.setFontSize(12);
    doc.setTextColor(30);
    doc.text("Recommended Solutions", 14, y);
    y += 5;
    doc.autoTable({
      head: [["Priority", "Solution", "Description"]],
      body: solutions.map((s, i) => [i + 1, s.title, s.desc]),
      startY: y,
      theme: "grid",
      headStyles: { fillColor: [40, 160, 80] },
      styles: { fontSize: 8, cellWidth: "wrap" },
      columnStyles: { 2: { cellWidth: 100 } },
    });
  }

  doc.save(`spm-report-${Date.now()}.pdf`);
}
