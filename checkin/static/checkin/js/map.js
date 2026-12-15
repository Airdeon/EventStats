(function () {
    "use strict";

    const mapContainer = document.getElementById("map-container");
    if (!mapContainer) {
        return;
    }

    function cssVar(name, fallback) {
        const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
        return value || fallback;
    }

    function hexToRgb(hex) {
        const clean = hex.replace("#", "").trim();
        const bigint = parseInt(clean, 16);
        return [(bigint >> 16) & 255, (bigint >> 8) & 255, bigint & 255];
    }

    function interpolateColor(hexStart, hexEnd, ratio) {
        const start = hexToRgb(hexStart);
        const end = hexToRgb(hexEnd);
        const mixed = start.map(function (channel, index) {
            return Math.round(channel + (end[index] - channel) * ratio);
        });
        return "rgb(" + mixed.join(",") + ")";
    }

    function colorForCount(count, maxCount) {
        if (count === 0 || maxCount === 0) {
            return cssVar("--color-map-empty", "#e2e8f0");
        }
        const ratio = count / maxCount;
        const low = cssVar("--color-map-low", "#93c5fd");
        const high = cssVar("--color-map-high", "#1d4ed8");
        return interpolateColor(low, high, ratio);
    }

    function findDepartmentPath(svg, code) {
        return (
            svg.querySelector('[id="' + code + '"]') ||
            svg.querySelector('[id="FR-' + code + '"]') ||
            svg.querySelector('[data-code="' + code + '"]')
        );
    }

    const SVG_NS = "http://www.w3.org/2000/svg";

    function setTooltip(path, text) {
        path.querySelectorAll("title").forEach(function (existing) {
            existing.remove();
        });
        const title = document.createElementNS(SVG_NS, "title");
        title.textContent = text;
        path.appendChild(title);
    }

    function renderLegend(maxCount) {
        const legendEl = document.getElementById("map-legend");
        if (!legendEl) {
            return;
        }
        legendEl.textContent = "";
        if (maxCount === 0) {
            return;
        }

        const empty = document.createElement("span");
        empty.className = "map-legend-item";
        const swatch = document.createElement("span");
        swatch.className = "map-legend-swatch";
        swatch.style.background = cssVar("--color-map-empty", "#e2e8f0");
        empty.appendChild(swatch);
        empty.appendChild(document.createTextNode("Aucune visite"));

        const scale = document.createElement("span");
        scale.className = "map-legend-item";
        const low = document.createElement("span");
        low.textContent = "1";
        const bar = document.createElement("span");
        bar.className = "map-legend-bar";
        bar.style.background =
            "linear-gradient(90deg, " + cssVar("--color-map-low", "#93c5fd") + ", " + cssVar("--color-map-high", "#1d4ed8") + ")";
        const high = document.createElement("span");
        high.textContent = String(maxCount) + (maxCount > 1 ? " visiteurs" : " visiteur");
        scale.appendChild(low);
        scale.appendChild(bar);
        scale.appendChild(high);

        legendEl.appendChild(empty);
        legendEl.appendChild(scale);
    }

    function renderOffMap(rows) {
        const extraEl = document.getElementById("map-extra");
        if (!extraEl) {
            return;
        }
        extraEl.textContent = "";
        if (rows.length === 0) {
            extraEl.hidden = true;
            return;
        }
        extraEl.hidden = false;
        const label = document.createElement("strong");
        label.textContent = "Hors carte : ";
        extraEl.appendChild(label);
        extraEl.appendChild(
            document.createTextNode(
                rows
                    .map(function (row) {
                        return row.origin__code + " — " + row.origin__nom + " (" + row.nombre + ")";
                    })
                    .join(" · ")
            )
        );
    }

    function applyColors(svg, ranking) {
        const counts = {};
        const names = {};
        ranking.forEach(function (row) {
            counts[row.origin__code] = row.nombre;
            names[row.origin__code] = row.origin__nom;
        });
        const maxCount = Math.max(0, ...Object.values(counts));

        svg.querySelectorAll("path").forEach(function (path) {
            path.setAttribute("fill", cssVar("--color-map-empty", "#e2e8f0"));
            path.setAttribute("stroke", cssVar("--color-surface-border", "#9ca3af"));
            path.setAttribute("stroke-width", "0.5");
            setTooltip(path, (path.getAttribute("aria-label") || path.id) + " : aucune visite");
        });

        // Les DOM-TOM, les pays étrangers et « Autre pays » n'ont pas de tracé : on les liste sous la carte.
        const offMap = [];
        ranking.forEach(function (row) {
            const path = findDepartmentPath(svg, row.origin__code);
            if (!path) {
                offMap.push(row);
                return;
            }
            path.setAttribute("fill", colorForCount(row.nombre, maxCount));
            setTooltip(path, row.origin__code + " — " + names[row.origin__code] + " : " + row.nombre);
        });

        renderLegend(maxCount);
        renderOffMap(offMap);
    }

    let svgRoot = null;
    let lastRanking = [];

    fetch(mapContainer.dataset.svgUrl)
        .then(function (response) {
            return response.text();
        })
        .then(function (svgText) {
            mapContainer.innerHTML = svgText;
            svgRoot = mapContainer.querySelector("svg");
            lastRanking = JSON.parse(document.getElementById("ranking-data").textContent);
            applyColors(svgRoot, lastRanking);
        });

    window.updateMapColors = function (ranking) {
        lastRanking = ranking;
        if (svgRoot) {
            applyColors(svgRoot, ranking);
        }
    };

    document.addEventListener("themechange", function () {
        if (svgRoot) {
            applyColors(svgRoot, lastRanking);
        }
    });
})();
