(function () {
  function detectOS() {
    var plat = (
      (navigator.userAgentData && navigator.userAgentData.platform) ||
      navigator.platform ||
      navigator.userAgent ||
      ""
    ).toLowerCase();
    if (plat.indexOf("win") !== -1) return "Windows";
    if (plat.indexOf("mac") !== -1 || plat.indexOf("darwin") !== -1) return "macOS";
    if (plat.indexOf("linux") !== -1 || plat.indexOf("x11") !== -1) return "Linux";
    return "macOS";
  }

  var CATALOG = {
    "tape-echo": {
      name: "Tape Echo",
      macOS: { file: "TapeEcho-macOS.zip", note: "AU / VST3 / Standalone (.zip)" },
      Windows: { file: "TapeEcho-Windows.exe", note: "VST3 / Standalone (.exe)" },
      Linux: { file: "TapeEcho-Linux.deb", note: "VST3 / LV2 / Standalone (.deb)" }
    },
    "phosphor-drift": {
      name: "Phosphor Drift",
      macOS: { file: "PhosphorDrift-macOS.zip", note: "AU / VST3 / Standalone (.zip)" },
      Windows: null,
      Linux: null
    },
    "cosmic-rays": {
      name: "Cosmic Rays",
      macOS: { file: "CosmicRays-macOS.zip", note: "AU / VST3 / Standalone (.zip)" },
      Windows: { file: "CosmicRays-Windows.exe", note: "VST3 / Standalone (.exe)" },
      Linux: { file: "CosmicRays-Linux.deb", note: "VST3 / LV2 / Standalone (.deb)" }
    },
    "one-ring": {
      name: "One Ring",
      macOS: { file: "OneRing-macOS.zip", note: "macOS Apple Silicon (.zip)" },
      Windows: { file: "OneRing-Windows-Setup.exe", note: "Windows x64 (.exe)" },
      Linux: null
    }
  };

  var OS_ORDER = ["macOS", "Windows", "Linux"];
  var detected = detectOS();

  document.querySelectorAll("[data-vg-download]").forEach(function (el) {
    var slug = el.getAttribute("data-vg-download");
    var base = el.getAttribute("data-base") || "./";
    var item = CATALOG[slug];
    if (!item) return;

    var primaryOS = item[detected] ? detected : "macOS";
    var primary = item[primaryOS];

    var html = '<div class="vg-dl-wrap" style="display:flex;flex-direction:column;gap:10px;width:100%;">';
    html += '<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;">';
    if (primary) {
      html +=
        '<a class="btn btn-primary" href="' +
        base +
        "downloads/" +
        primary.file +
        '" download>Download ' +
        item.name +
        " for " +
        primaryOS +
        " (Free)</a>";
    }
    html +=
      '<a class="btn btn-amber" href="https://ko-fi.com/verygooddesigns" target="_blank" rel="noopener">Buy My Son a Coffee ($0+ PWYW)</a>';
    html += "</div>";

    html +=
      '<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:12px;color:#94a3b8;">';
    html +=
      '<span style="color:#cbd5e1;font-weight:600;">Detected OS: ' +
      detected +
      " · All Platforms:</span>";
    OS_ORDER.forEach(function (os) {
      var entry = item[os];
      if (entry) {
        var activeStyle =
          os === primaryOS
            ? "border-color:#f59e0b;color:#fde68a;background:rgba(245,158,11,0.12);"
            : "border-color:#334155;color:#cbd5e1;background:rgba(15,23,42,0.55);";
        html +=
          '<a href="' +
          base +
          "downloads/" +
          entry.file +
          '" download style="padding:4px 10px;border-radius:6px;border:1px solid;' +
          activeStyle +
          'text-decoration:none;font-weight:600;" title="' +
          entry.note +
          '">' +
          os +
          " · " +
          entry.note +
          "</a>";
      } else {
        html +=
          '<span style="padding:4px 10px;border-radius:6px;border:1px dashed #334155;color:#64748b;" title="Not yet built">' +
          os +
          " · Coming Soon</span>";
      }
    });
    html += "</div></div>";
    el.innerHTML = html;
  });

  document.querySelectorAll("[data-vg-quick]").forEach(function (a) {
    var slug = a.getAttribute("data-vg-quick");
    var item = CATALOG[slug];
    if (!item) return;
    var primaryOS = item[detected] ? detected : "macOS";
    var entry = item[primaryOS];
    if (!entry) return;
    var detailsHref = a.getAttribute("href");
    a.setAttribute("href", "./downloads/" + entry.file);
    a.setAttribute("download", "");
    a.textContent = "Download (" + primaryOS + ")";
    if (detailsHref && detailsHref !== "#") {
      var info = document.createElement("a");
      info.className = "btn btn-secondary";
      info.href = detailsHref;
      info.textContent = "Page & Demo →";
      a.parentNode.appendChild(info);
    }
  });
})();
