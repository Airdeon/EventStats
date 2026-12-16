(function () {
    "use strict";

    const keyFiguresEl = document.getElementById("key-figures");
    if (!keyFiguresEl) {
        return;
    }

    function cssVar(name, fallback) {
        const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
        return value || fallback;
    }

    function chartColors() {
        return {
            text: cssVar("--color-text", "#1a1a1a"),
            grid: cssVar("--color-surface-border", "#e5e7eb"),
            accent: cssVar("--color-accent-solid", "#2563eb"),
        };
    }

    function chartOptionsWithTheme(extra) {
        const colors = chartColors();
        return Object.assign(
            {
                responsive: true,
                color: colors.text,
                scales: {
                    x: { ticks: { color: colors.text }, grid: { color: colors.grid } },
                    y: { ticks: { color: colors.text }, grid: { color: colors.grid } },
                },
                plugins: {
                    legend: { labels: { color: colors.text } },
                },
            },
            extra || {}
        );
    }

    // Classement : seules les 10 premières lignes sont visibles tant que « Voir tout » n'est pas actionné.
    // Le repli est posé par le script : sans JavaScript, toutes les lignes restent visibles.
    const rankingPanel = document.getElementById("ranking-panel");
    const rankingToggle = document.getElementById("ranking-toggle");
    if (rankingPanel && rankingToggle) {
        rankingPanel.classList.add("is-folded");
        rankingToggle.addEventListener("click", function () {
            const folded = rankingPanel.classList.toggle("is-folded");
            rankingToggle.textContent = folded ? "Voir tout (" + rankingToggle.dataset.total + ")" : "Réduire";
            rankingToggle.setAttribute("aria-expanded", folded ? "false" : "true");
        });
    }

    const statsDataUrl = keyFiguresEl.dataset.statsDataUrl;
    const editionId = keyFiguresEl.dataset.editionId;
    const isCurrentEdition = keyFiguresEl.dataset.isCurrent === "true";

    const evolutionData = JSON.parse(document.getElementById("evolution-data").textContent);

    // Les heures arrivent déjà en heure locale de l'événement (« 2026-12-14T10:00:00+01:00 ») :
    // on lit la date et l'heure dans la chaîne, sans passer par le fuseau du navigateur.
    function parseHour(iso) {
        const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2})/.exec(iso);
        if (!match) {
            return null;
        }
        return {
            date: new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3]))),
            hour: Number(match[4]),
        };
    }

    function hourLabel(iso) {
        const parsed = parseHour(iso);
        if (!parsed) {
            return iso;
        }
        const day = parsed.date.toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", timeZone: "UTC" });
        return day + " · " + parsed.hour + " h";
    }

    function hourTitle(iso) {
        const parsed = parseHour(iso);
        if (!parsed) {
            return iso;
        }
        const day = parsed.date.toLocaleDateString("fr-FR", {
            weekday: "long",
            day: "numeric",
            month: "long",
            year: "numeric",
            timeZone: "UTC",
        });
        return day + ", " + parsed.hour + " h – " + (parsed.hour + 1) + " h";
    }

    const evolutionChart = new Chart(document.getElementById("evolution-chart"), {
        type: "bar",
        data: {
            labels: evolutionData.map(function (row) { return row.heure; }),
            datasets: [{
                label: "Visiteurs",
                data: evolutionData.map(function (row) { return row.nombre; }),
                backgroundColor: chartColors().accent,
                borderRadius: 4,
            }],
        },
        options: chartOptionsWithTheme({
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        title: function (items) { return hourTitle(items[0].label); },
                    },
                },
            },
            scales: {
                x: {
                    ticks: {
                        color: chartColors().text,
                        autoSkip: true,
                        maxTicksLimit: 10,
                        maxRotation: 0,
                        callback: function (value) { return hourLabel(this.getLabelForValue(value)); },
                    },
                    grid: { color: chartColors().grid },
                },
                y: {
                    beginAtZero: true,
                    ticks: { color: chartColors().text, precision: 0 },
                    grid: { color: chartColors().grid },
                },
            },
        }),
    });

    // Même présentation que le gabarit serveur : « ▲ +12 % vs Édition 2025 (230) ».
    function renderComparison(comparison) {
        const compareEl = document.getElementById("kpi-compare");
        if (!compareEl || !comparison) {
            return;
        }
        let trend = "=";
        if (comparison.difference > 0) {
            trend = "▲ +" + comparison.pourcentage + " %";
        } else if (comparison.difference < 0) {
            trend = "▼ " + comparison.pourcentage + " %";
        }
        compareEl.textContent = trend + " vs " + comparison.previous_nom + " (" + comparison.previous_total + ")";
    }

    function applyData(data) {
        renderComparison(data.comparison);
        document.getElementById("total-visiteurs").textContent = data.key_figures.total_visiteurs;
        document.getElementById("total-departements").textContent = data.key_figures.nombre_departements;
        document.getElementById("total-pays").textContent = data.key_figures.nombre_pays;

        evolutionChart.data.labels = data.hourly_evolution.map(function (row) { return row.heure; });
        evolutionChart.data.datasets[0].data = data.hourly_evolution.map(function (row) { return row.nombre; });
        evolutionChart.update();

        if (window.updateMapColors) {
            window.updateMapColors(data.ranking);
        }
    }

    function refreshChartTheme() {
        const colors = chartColors();
        evolutionChart.options.color = colors.text;
        evolutionChart.options.scales.x.ticks.color = colors.text;
        evolutionChart.options.scales.x.grid.color = colors.grid;
        evolutionChart.options.scales.y.ticks.color = colors.text;
        evolutionChart.options.scales.y.grid.color = colors.grid;
        evolutionChart.data.datasets[0].backgroundColor = colors.accent;
        evolutionChart.update();
    }

    document.addEventListener("themechange", refreshChartTheme);

    if (isCurrentEdition) {
        window.setInterval(function () {
            fetch(statsDataUrl + "?edition=" + editionId)
                .then(function (response) {
                    return response.json();
                })
                .then(applyData)
                .catch(function () {
                    // Échec silencieux : nouvelle tentative au prochain intervalle.
                });
        }, 30000);
    }
})();
