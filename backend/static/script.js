// TrafficVision dashboard interactions
// Demo interface only: all traffic figures and map data are simulated.

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

document.addEventListener("DOMContentLoaded", () => {
  // Render Lucide icons when the library is available.
  if (window.lucide) window.lucide.createIcons();

  // Live clock and date.
  function updateClock() {
    const now = new Date();
    const clock = $("#clock");
    const dateLabel = $("#dateLabel");

    if (clock) {
      clock.textContent = now.toLocaleTimeString("en-IN", {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: false
      });
    }

    if (dateLabel) {
      dateLabel.textContent = now.toLocaleDateString("en-IN", {
        weekday: "short",
        day: "2-digit",
        month: "short",
        year: "numeric"
      });
    }
  }

  updateClock();
  window.setInterval(updateClock, 1000);

  // Small notification message at the bottom-right of the page.
  let toastTimer;
  function showToast(message) {
    const toast = $("#toast");
    if (!toast) return;

    toast.textContent = message;
    toast.classList.add("show");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove("show"), 2800);
  }

  // Mobile sidebar.
  const sidebar = $("#sidebar");
  const menuButton = $("#menuBtn");

  menuButton?.addEventListener("click", () => {
    sidebar?.classList.toggle("open");
  });

  // Sidebar navigation active state.
  $$(".nav-item").forEach((item) => {
    item.addEventListener("click", () => {
      $$(".nav-item").forEach((navItem) => navItem.classList.remove("active"));
      item.classList.add("active");

      if (window.innerWidth <= 900) {
        sidebar?.classList.remove("open");
      }
    });
  });

  // Refresh simulated traffic statistics.
  $("#refreshBtn")?.addEventListener("click", (event) => {
    const button = event.currentTarget;
    const vehicleCount = $("#vehicleCount");
    const averageSpeed = $("#avgSpeed");

    button.disabled = true;
    button.setAttribute("aria-busy", "true");

    if (vehicleCount) {
      const newCount = 24750 + Math.floor(Math.random() * 500);
      vehicleCount.textContent = newCount.toLocaleString("en-IN");
    }

    if (averageSpeed) {
      averageSpeed.textContent = String(38 + Math.floor(Math.random() * 11));
    }

    window.setTimeout(() => {
      button.disabled = false;
      button.removeAttribute("aria-busy");
      showToast("Traffic data refreshed successfully. Demo values updated.");
    }, 550);
  });

  // Export the current dashboard summary as a CSV report.
  $("#exportBtn")?.addEventListener("click", () => {
    const rows = [
      ["TrafficVision traffic report", ""],
      ["Generated at", new Date().toLocaleString("en-IN")],
      ["Metric", "Value"],
      ["Total vehicles", $("#vehicleCount")?.textContent?.trim() || "N/A"],
      ["Average speed", `${$("#avgSpeed")?.textContent?.trim() || "N/A"} km/h`],
      ["Active incidents", $("#incidentCount")?.textContent?.trim() || "N/A"],
      ["Network efficiency", "87%"],
      ["Data type", "Simulated demo data"]
    ];

    const csv = rows
      .map((row) => row.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(","))
      .join("\r\n");

    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const downloadLink = document.createElement("a");

    downloadLink.href = url;
    downloadLink.download = `trafficvision-report-${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(downloadLink);
    downloadLink.click();
    downloadLink.remove();
    URL.revokeObjectURL(url);

    showToast("Traffic report downloaded.");
  });

  // Notification button.
  $("#notificationBtn")?.addEventListener("click", () => {
    showToast("You have 3 active traffic alerts.");
  });

  // Map marker information tooltips.
  const mapCanvas = $("#mapCanvas");
  const mapTooltip = $("#mapTooltip");

  $$(".map-marker").forEach((marker) => {
    marker.addEventListener("click", (event) => {
      event.stopPropagation();
      if (!mapTooltip || !mapCanvas) return;

      const markerRect = marker.getBoundingClientRect();
      const mapRect = mapCanvas.getBoundingClientRect();

      const title = marker.dataset.title || "Traffic location";
      const status = marker.dataset.status || "Status unavailable";
      const speed = marker.dataset.speed || "N/A";

      // Use textContent for safe insertion of marker details.
      mapTooltip.replaceChildren();
      const heading = document.createElement("b");
      heading.textContent = title;
      const details = document.createElement("span");
      details.innerHTML = "";
      details.append(
        document.createTextNode(`${status} · Average speed: ${speed}`)
      );
      mapTooltip.append(heading, details);

      const left = Math.min(markerRect.left - mapRect.left + 18, mapRect.width - 175);
      const top = Math.max(8, markerRect.top - mapRect.top - 52);
      mapTooltip.style.left = `${Math.max(8, left)}px`;
      mapTooltip.style.top = `${top}px`;
      mapTooltip.classList.add("show");
    });
  });

  mapCanvas?.addEventListener("click", (event) => {
    if (!event.target.closest(".map-marker")) {
      mapTooltip?.classList.remove("show");
    }
  });

  // Map layer selector.
  $$(".map-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      $$(".map-tab").forEach((button) => button.classList.remove("active"));
      tab.classList.add("active");

      const messages = {
        traffic: "Traffic flow layer selected.",
        incidents: "Incident layer selected · 3 active incidents.",
        cameras: "Camera layer selected · 12 cameras online."
      };

      showToast(messages[tab.dataset.layer] || "Map layer selected.");
    });
  });

  // Illustrative map zoom.
  let zoomLevel = 1;
  function applyMapZoom() {
    const roads = $(".roads");
    if (roads) {
      roads.style.transform = `scale(${zoomLevel})`;
      roads.style.transformOrigin = "center";
    }
  }

  $("#zoomIn")?.addEventListener("click", () => {
    zoomLevel = Math.min(1.4, zoomLevel + 0.1);
    applyMapZoom();
  });

  $("#zoomOut")?.addEventListener("click", () => {
    zoomLevel = Math.max(0.8, zoomLevel - 0.1);
    applyMapZoom();
  });

  // Traffic flow chart.
  const chartData = {
    today: [1.1, 1.5, 2.9, 3.9, 3.3, 2.7, 3.5, 4.5, 3.8, 3.1, 2.8, 3.6, 4.1, 3.2, 2.5, 2.1, 1.6],
    week:  [1.8, 2.1, 2.7, 3.2, 2.8, 3.9, 3.4, 4.2, 3.7, 3.1, 3.8, 4.4, 3.6, 3.2, 2.7, 2.4, 1.9]
  };

  function drawChart(values) {
    const line = $("#chartLine");
    const area = $("#chartArea");
    if (!line || !area) return;

    const width = 500;
    const height = 180;
    const padding = 8;
    const points = values.map((value, index) => {
      const x = padding + (index * (width - padding * 2)) / (values.length - 1);
      const y = height - (value / 5) * (height - 12);
      return [x, y];
    });

    const path = points
      .map(([x, y], index) => `${index === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`)
      .join(" ");

    line.setAttribute("d", path);
    area.setAttribute(
      "d",
      `${path} L ${width - padding} ${height} L ${padding} ${height} Z`
    );
  }

  drawChart(chartData.today);

  $("#chartRange")?.addEventListener("change", (event) => {
    const isWeek = event.target.value === "week";
    drawChart(isWeek ? chartData.week : chartData.today);

    const total = $("#chartTotal");
    if (total) total.textContent = isWeek ? "126,840" : "18,420";

    const label = $(".chart-summary small");
    if (label) label.textContent = isWeek ? "Vehicles this week" : "Vehicles today";

    showToast(isWeek ? "Showing this week's traffic volume." : "Showing today's traffic volume.");
  });

  // Incident detail buttons.
  $$(".row-more").forEach((button) => {
    button.addEventListener("click", () => {
      const incident = button.closest(".incident-row");
      const name = incident?.querySelector(".incident-info b")?.textContent || "Incident";
      showToast(`${name}: incident details are part of the demo interface.`);
    });
  });

  // Keep the incident badge and summary count in sync with visible incident rows.
  const incidentRows = $$(".incident-row");
  const incidentCount = $("#incidentCount");
  const sideIncidentCount = $("#sideIncidentCount");

  if (incidentCount) incidentCount.textContent = String(incidentRows.length).padStart(2, "0");
  if (sideIncidentCount) sideIncidentCount.textContent = String(incidentRows.length);
});
