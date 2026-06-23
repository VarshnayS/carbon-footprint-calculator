document.addEventListener("DOMContentLoaded", () => {
    const forms = document.querySelectorAll("form[data-loading-label]");
    const exampleButtons = document.querySelectorAll("[data-example-origin]");
    const swapButtons = document.querySelectorAll("[data-swap-route]");
    const mapCards = document.querySelectorAll(".trip-map");

    forms.forEach((form) => {
        updateModeTiles(form);

        form.addEventListener("change", (event) => {
            if (event.target.matches("input[name='mode']")) {
                updateModeTiles(form);
            }
        });

        form.addEventListener("submit", () => {
            const button = form.querySelector("button[type='submit']");
            if (!button) {
                return;
            }

            button.dataset.originalLabel = button.textContent;
            button.textContent = form.dataset.loadingLabel;
            button.disabled = true;
        });
    });

    exampleButtons.forEach((button) => {
        button.addEventListener("click", () => {
            const form = button.closest("form");
            if (!form) {
                return;
            }

            const originInput = form.querySelector("input[name='origin']");
            const destinationInput = form.querySelector("input[name='destination']");
            const modeInputs = form.querySelectorAll("input[name='mode']");

            if (originInput) {
                originInput.value = button.dataset.exampleOrigin || "";
            }
            if (destinationInput) {
                destinationInput.value = button.dataset.exampleDestination || "";
            }
            if (modeInputs.length && button.dataset.exampleMode) {
                modeInputs.forEach((input) => {
                    input.checked = input.value === button.dataset.exampleMode;
                });
                updateModeTiles(form);
            }

            form.querySelectorAll("[data-example-origin]").forEach((exampleButton) => {
                exampleButton.classList.toggle("is-active", exampleButton === button);
            });
        });
    });

    swapButtons.forEach((button) => {
        button.addEventListener("click", () => {
            const form = button.closest("form");
            if (!form) {
                return;
            }

            const originInput = form.querySelector("input[name='origin']");
            const destinationInput = form.querySelector("input[name='destination']");
            if (!originInput || !destinationInput) {
                return;
            }

            const originValue = originInput.value;
            originInput.value = destinationInput.value;
            destinationInput.value = originValue;
            originInput.focus();
        });
    });

    mapCards.forEach((container, index) => {
        const dataScript = container.parentElement?.querySelector(".trip-map-data");
        if (!dataScript || typeof L === "undefined") {
            container.remove();
            return;
        }

        let mapData;
        try {
            mapData = JSON.parse(dataScript.textContent || "{}");
        } catch (error) {
            container.remove();
            return;
        }

        if (!mapData.origin || !mapData.destination || !Array.isArray(mapData.path) || mapData.path.length < 2) {
            container.remove();
            return;
        }

        const map = L.map(container, {
            scrollWheelZoom: false,
            zoomControl: true,
        });

        L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
            attribution: "&copy; OpenStreetMap contributors",
            maxZoom: 18,
        }).addTo(map);

        const origin = [mapData.origin.lat, mapData.origin.lon];
        const destination = [mapData.destination.lat, mapData.destination.lon];
        const path = mapData.path;

        L.marker(origin).addTo(map).bindPopup(`<strong>Origin</strong><br>${escapeHtml(mapData.origin.label)}`);
        L.marker(destination).addTo(map).bindPopup(`<strong>Destination</strong><br>${escapeHtml(mapData.destination.label)}`);

        const routeLine = L.polyline(path, {
            color: mapData.is_estimated ? "#ee7357" : "#2fa66d",
            weight: 5,
            opacity: 0.88,
            dashArray: mapData.is_estimated ? "8 8" : null,
        }).addTo(map);

        map.fitBounds(routeLine.getBounds(), { padding: [28, 28] });

        // Fix map sizing after fonts and layout settle.
        window.setTimeout(() => {
            map.invalidateSize();
        }, 150 + (index * 30));
    });
});

function updateModeTiles(form) {
    const modeInputs = form.querySelectorAll("input[name='mode']");
    modeInputs.forEach((input) => {
        const tile = input.closest(".mode-tile");
        if (tile) {
            tile.classList.toggle("is-selected", input.checked);
        }
    });
}

function escapeHtml(value) {
    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
}
