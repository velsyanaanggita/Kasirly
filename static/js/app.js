
// ==========================================
// DARK MODE & LIGHT MODE
// ==========================================

document.addEventListener("DOMContentLoaded", function () {

    const themeToggle = document.getElementById("themeToggle");
    const root = document.documentElement;

    if (themeToggle) {

        themeToggle.addEventListener("click", function () {

            const currentTheme = root.getAttribute("data-theme");

            const newTheme =
                currentTheme === "dark" ? "light" : "dark";

            root.setAttribute("data-theme", newTheme);

            // Simpan tema yang dipilih
            try {
                localStorage.setItem("wp-theme", newTheme);
            } catch (error) {
                console.warn("Tema tidak dapat disimpan.");
            }

        });

    }

});

// ==========================================
// PREVIEW FOTO PRODUK
// ==========================================

document.addEventListener("DOMContentLoaded", function () {

    document.querySelectorAll(".photo-input").forEach(function (input) {

        input.addEventListener("change", function () {

            const picker = input.closest(".photo-picker");
            const preview = picker.querySelector(".photo-preview");
            const placeholder = picker.querySelector(".photo-placeholder");

            const file = input.files[0];

            if (!file) {
                preview.hidden = true;
                preview.removeAttribute("src");
                placeholder.style.display = "flex";
                picker.classList.remove("has-photo");
                return;
            }

            // Validasi ukuran foto
            if (file.size > 2 * 1024 * 1024) {
                alert("Ukuran foto maksimal 2 MB!");
                input.value = "";
                preview.hidden = true;
                preview.removeAttribute("src");
                placeholder.style.display = "flex";
                picker.classList.remove("has-photo");
                return;
            }

            const reader = new FileReader();

            reader.onload = function (event) {
                preview.src = event.target.result;
                preview.hidden = false;

                placeholder.style.display = "none";
                picker.classList.add("has-photo");
            };

            reader.readAsDataURL(file);

        });

    });

});


// ==========================================
// GRAFIK DASHBOARD, STOK DAN LAPORAN
// ==========================================

document.addEventListener("DOMContentLoaded", function () {

    const chartData = document.getElementById("chartData");

    if (!chartData) return;

    if (typeof Chart === "undefined") {
        console.error("Chart.js gagal dimuat.");
        return;
    }

    let data;

    try {
        data = JSON.parse(chartData.dataset.json);
    } catch (error) {
        console.error("Data grafik tidak valid.", error);
        return;
    }

    function drawChart(id, type, labels, values, title, colors) {

        const canvas = document.getElementById(id);

        if (!canvas) return;

        const oldChart = Chart.getChart(canvas);

        if (oldChart) {
            oldChart.destroy();
        }

        const textColor = getComputedStyle(
            document.documentElement
        ).getPropertyValue("--text").trim() || "#64748b";

        new Chart(canvas, {
            type: type,

            data: {
                labels: labels,
                datasets: [{
                    label: title,
                    data: values,
                    backgroundColor: colors,
                    borderColor: "#16845b",
                    borderWidth: type === "line" ? 3 : 0,
                    borderRadius: 6,
                    tension: 0.35,
                    fill: type === "line"
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                plugins: {
                    legend: {
                        display: type === "doughnut",
                        labels: {
                            color: textColor
                        }
                    }
                },

                scales: type === "doughnut" ? {} : {
                    x: {
                        ticks: {
                            color: textColor
                        }
                    },
                    y: {
                        beginAtZero: true,
                        ticks: {
                            color: textColor
                        }
                    }
                }
            }
        });
    }

    function renderAllCharts() {

        if (data.sales) {
            drawChart(
                "salesChart",
                "line",
                data.sales.labels,
                data.sales.revenue,
                "Omzet Penjualan",
                "rgba(22,132,91,0.2)"
            );
        }

        if (data.stock) {

            const colors = data.stock.stock.map(stock => {
                if (stock === 0) return "#d65151";
                if (stock <= data.stock.low_limit)
                    return "#e9a23b";
                return "#2fa36b";
            });

            drawChart(
                "stockChart",
                "bar",
                data.stock.labels,
                data.stock.stock,
                "Jumlah Persediaan",
                colors
            );

            drawChart(
                "stockStatusChart",
                "doughnut",
                data.stock.status_labels,
                data.stock.status_values,
                "Status Persediaan",
                ["#2fa36b", "#e9a23b", "#d65151"]
            );
        }

        if (data.top) {
            drawChart(
                "topChart",
                "bar",
                data.top.labels,
                data.top.units,
                "Unit Terjual",
                "#16845b"
            );
        }
    }

    renderAllCharts();

    const observer = new MutationObserver(renderAllCharts);

    observer.observe(document.documentElement, {
        attributes: true,
        attributeFilter: ["data-theme"]
    });

});



// ==========================================
// PENCARIAN PRODUK
// ==========================================

document.addEventListener("DOMContentLoaded", function () {

    const searchInput = document.getElementById("searchInput");
    const productTable = document.getElementById("productTable");

    if (!searchInput || !productTable) return;

    searchInput.addEventListener("input", function () {

        const keyword = searchInput.value.toLowerCase().trim();

        const rows = productTable.querySelectorAll("tbody tr");

        rows.forEach(function (row) {

            const productCell = row.querySelector(".product-cell");

            if (!productCell) return;

            const productName =
                productCell.textContent.toLowerCase().trim();

            row.style.display =
                productName.includes(keyword) ? "" : "none";

        });

    });

});

// ==========================================
// PEMILIHAN PRODUK KASIR
// ==========================================

document.addEventListener("DOMContentLoaded", function () {

    const productSelect =
        document.getElementById("productSelect");

    const qtyInput =
        document.getElementById("qtyInput");

    const productTiles =
        document.querySelectorAll(".product-tile");

    if (!productSelect || !qtyInput) return;

    function updateSelection() {

        productTiles.forEach(function (tile) {

            tile.classList.toggle(
                "selected",
                tile.dataset.id === productSelect.value
            );

        });

    }

    productTiles.forEach(function (tile) {

        tile.addEventListener("click", function () {

            if (tile.disabled) return;

            productSelect.value = tile.dataset.id;

            qtyInput.value = 1;

            updateSelection();

            qtyInput.focus();

        });

    });

    productSelect.addEventListener("change", updateSelection);

    updateSelection();

});