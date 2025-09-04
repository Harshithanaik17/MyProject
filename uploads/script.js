// 🌑 Dark Mode Toggle
const darkModeToggle = document.getElementById("dark-mode-toggle");

if (darkModeToggle) {
    darkModeToggle.addEventListener("click", () => {
        document.body.classList.toggle("dark-mode");
        localStorage.setItem("darkMode", document.body.classList.contains("dark-mode"));
    });

    // Load User Preference
    if (localStorage.getItem("darkMode") === "true") {
        document.body.classList.add("dark-mode");
    }
}

// 📊 Live CO₂ Stats (Homepage)
const co2Counter = document.getElementById("co2-counter");

if (co2Counter) {
    let co2Value = 418;
    let intervalId = null; // ✅ Store interval ID

    function updateCO2Counter() {
        co2Value += Math.random() * 0.05;
        co2Counter.innerText = co2Value.toFixed(3) + " ppm";
    }

    function startCO2Counter() {
        if (!intervalId) {  // ✅ Prevent multiple intervals
            intervalId = setInterval(updateCO2Counter, 3000);
        }
    }

    function stopCO2Counter() {
        clearInterval(intervalId);
        intervalId = null;
    }

    document.addEventListener("visibilitychange", function () {
        if (document.visibilityState === "visible") {
            startCO2Counter();
        } else {
            stopCO2Counter();
        }
    });

    startCO2Counter(); // ✅ Start updating only when needed
}

// 🚗 CO₂ Estimation Calculation (Manual Entry)
const estimateBtn = document.getElementById("estimate-btn");

if (estimateBtn) {
    estimateBtn.addEventListener("click", function () {
        let engineSize = parseFloat(document.getElementById("engine-size").value);
        let fuelType = document.getElementById("fuel-type").value;
        let co2Emission = 0;

        if (fuelType === "petrol") co2Emission = engineSize * 2.3;
        else if (fuelType === "diesel") co2Emission = engineSize * 2.7;
        else co2Emission = 0;

        document.getElementById("co2-result").innerHTML = `Estimated CO₂: <strong>${co2Emission.toFixed(2)} g/km</strong>`;
        document.getElementById("co2-result-box").classList.remove("d-none");
    });
}

// 📥 Upload Image & Send to Backend
const uploadImage = document.getElementById("upload-image");

if (uploadImage) {
    uploadImage.addEventListener("change", function () {
        let file = this.files[0];
        if (file) {
            let reader = new FileReader();
            reader.onload = function (e) {
                document.getElementById("image-preview").src = e.target.result;
                document.getElementById("image-preview").classList.remove("d-none");
            };
            reader.readAsDataURL(file);

            let formData = new FormData();
            formData.append("file", file);

            fetch("/upload_image", {
                method: "POST",
                body: formData
            })
            .then(response => {
                if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);
                return response.json();
            })
            .then(data => {
                let resultBox = document.getElementById("co2-result");
                if (data.plate_number) {
                    resultBox.innerHTML = `Detected Plate: <strong>${data.plate_number}</strong>`;
                } else {
                    resultBox.innerHTML = "❌ Failed to detect vehicle number.";
                }
            })
            .catch(error => {
                console.error("❌ Upload Error:", error);
                document.getElementById("co2-result").innerHTML = "⚠️ Error processing image.";
            });
            
        }
    });
}

// 🏆 Green Rewards Points System
function updateGreenPoints(points) {
    let greenPoints = parseInt(localStorage.getItem("greenPoints")) || 0;
    greenPoints += points;
    localStorage.setItem("greenPoints", greenPoints);
    document.getElementById("user-points").innerText = greenPoints;
}

// 📖 Educational Page - Interactive Infographic
const learnSections = document.querySelectorAll(".learn-section");

learnSections.forEach(section => {
    section.addEventListener("click", function () {
        this.classList.toggle("expanded");
    });
});

// 🔄 Tab Switching for Manual Entry & Upload Image
function showTab(tab, event) {  // ✅ Added event parameter
    document.querySelectorAll(".tab-content").forEach(content => {
        content.classList.remove("active");
    });
    document.querySelectorAll(".tab-btn").forEach(button => {
        button.classList.remove("active");
    });
    document.getElementById(tab).classList.add("active");
    event.currentTarget.classList.add("active");  // ✅ Now it correctly references the clicked element
}

// 🎬 On Page Load
window.onload = function () {
    AOS.init(); // Initialize animations
};

// 🚗 Route-Based CO₂ Emission Calculation (Updated to match HTML)
const routeForm = document.getElementById("routeForm");

if (routeForm) {
    routeForm.addEventListener("submit", function(event) {
        event.preventDefault(); // Prevent page refresh

        let start = document.getElementById("start").value;
        let end = document.getElementById("end").value;
        let mode = document.getElementById("mode").value;

        console.log("🚀 Sending API Request:", { start, end, mode }); // Debugging Log

        fetch("/route_co2", {
            method: "POST",
            body: new URLSearchParams({ start, end, mode }),
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
        })
        .then(response => response.json())
        .then(data => {
    console.log("✅ API Response Received:", data); // Debugging Log

    let resultBox = document.getElementById("result");

    if (data.error) {
        resultBox.innerHTML = `<p class="text-danger">❌ Error: ${data.error}</p>`;
    } else {
        resultBox.innerHTML = `
            <p><strong>Estimated CO₂ Emissions:</strong> ${data.co2_emission_kg} kg</p>
            <p><strong>Distance:</strong> ${data.distance_km} km</p>
        `;
    }

    resultBox.classList.remove("d-none"); // Ensure result box is visible
})

        .catch(error => {
            console.error("⚠️ Fetch Error:", error);
            document.getElementById("result").innerHTML = "❌ Failed to fetch data.";
        });
    });
}

// 🚗 Route-Based CO₂ Emission Calculation
document.addEventListener("DOMContentLoaded", function() {
    const ecoRouteForm = document.getElementById("ecoRouteForm");

    if (ecoRouteForm) {
        ecoRouteForm.addEventListener("submit", function(event) {
            event.preventDefault(); // Prevent page refresh

            let start = document.getElementById("start").value;
            let end = document.getElementById("end").value;

            if (!start || !end) {
                alert("Please enter both start and end locations.");
                return;
            }

            console.log("🌱 Requesting Eco-Route CO₂ Data...", { start, end });

            fetch(`/eco_routes?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`)
                .then(response => response.json())
                .then(data => {
                    console.log("✅ Eco-Route API Response:", data); // Debugging Log

                    let ecoCo2Box = document.getElementById("eco-co2");
                    let defaultCo2Box = document.getElementById("default-co2");
                    let fuelSavingsBox = document.getElementById("fuel-savings");

                    if (data.error) {
                        ecoCo2Box.innerHTML = `<p class="text-danger">❌ ${data.error}</p>`;
                        defaultCo2Box.innerHTML = "-- g/km";
                        fuelSavingsBox.innerHTML = "--";
                    } else {
                        let routes = data.routes;
                        let co2Savings = data.co2_savings;

                        defaultCo2Box.innerHTML = `🚗 ${routes["driving-car"] ? routes["driving-car"].co2_emission_g + " g/km" : "--"}`;
                        ecoCo2Box.innerHTML = `🌿 ${routes["cycling-regular"] ? routes["cycling-regular"].co2_emission_g + " g/km" : "--"}`;
                        fuelSavingsBox.innerHTML = `💰 ${co2Savings["cycling-regular"] ? co2Savings["cycling-regular"] + " g/km saved" : "--"}`;
                    }
                })
                .catch(error => {
                    console.error("⚠️ Fetch Error:", error);
                    document.getElementById("eco-co2").innerHTML = "❌ Failed to fetch eco-route data.";
                });
        });
    }

    // Retrieve start & end locations from localStorage
    let start = localStorage.getItem("startLocation");
    let end = localStorage.getItem("endLocation");

    if (start && end) {
        console.log("🌱 Fetching Eco Routes for:", { start, end });

        fetch(`/eco_routes?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`)
            .then(response => response.json())
            .then(data => {
                console.log("✅ API Response:", data);

                let defaultCo2Box = document.getElementById("default-co2");
                let ecoCo2Box = document.getElementById("eco-co2");
                let fuelSavingsBox = document.getElementById("fuel-savings");

                if (data.error) {
                    ecoCo2Box.innerHTML = `<p class="text-danger">❌ ${data.error}</p>`;
                    defaultCo2Box.innerHTML = "-- g/km";
                    fuelSavingsBox.innerHTML = "--";
                } else {
                    let routes = data.routes;
                    let co2Savings = data.co2_savings;

                    defaultCo2Box.innerHTML = `🚗 ${routes["driving-car"] ? routes["driving-car"].co2_emission_g + " g/km" : "--"}`;
                    ecoCo2Box.innerHTML = `🌿 ${routes["cycling-regular"] ? routes["cycling-regular"].co2_emission_g + " g/km" : "--"}`;
                    fuelSavingsBox.innerHTML = `💰 ${co2Savings["cycling-regular"] ? co2Savings["cycling-regular"] + " g/km saved" : "--"}`;
                }
            })
            .catch(error => {
                console.error("⚠️ Fetch Error:", error);
                document.getElementById("eco-co2").innerHTML = "❌ Failed to fetch eco-route data.";
            });
    }
});

document.addEventListener("DOMContentLoaded", function () {
    const defaultCo2Elem = document.getElementById("defaultCo2");
    const ecoCo2Elem = document.getElementById("ecoCo2");
    const fuelSavingsElem = document.getElementById("fuelSavings");
    const progressElem = document.getElementById("progressBar");
    const suggestionsElem = document.getElementById("transportSuggestions");
    const routeMessageElem = document.getElementById("routeMessage");

    let start = localStorage.getItem("startLocation");
    let end = localStorage.getItem("endLocation");

    if (!start || !end) {
        routeMessageElem.innerHTML = `<span class="text-danger">❌ Error: Start and End locations are missing.</span>`;
        return;
    }

    console.log("🚀 Fetching Eco Route Data for:", start, end);

    fetch(`/eco_routes?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`)
        .then(response => response.json())
        .then(data => {
            console.log("✅ Eco Route API Response:", data);

            if (data.error) {
                routeMessageElem.innerHTML = `<span class="text-danger">❌ ${data.error}</span>`;
                return;
            }

            let routes = data.routes;
            let message = data.message;
            let suggestedTransport = data.suggested_transport;

            if (routes["driving-car"] && routes["cycling-regular"]) {
                let defaultCo2 = routes["driving-car"].co2_emission_g;
                let ecoCo2 = routes["cycling-regular"].co2_emission_g;
                let savings = defaultCo2 - ecoCo2;

                defaultCo2Elem.innerHTML = `${defaultCo2.toFixed(2)} g/km`;
                ecoCo2Elem.innerHTML = `${ecoCo2.toFixed(2)} g/km`;
                fuelSavingsElem.innerHTML = `$${(savings / 1000 * 1.5).toFixed(2)} saved`;

                let improvement = ((defaultCo2 - ecoCo2) / defaultCo2) * 100;
                progressElem.style.width = improvement + "%";
                progressElem.innerHTML = improvement.toFixed(1) + "%";
            } else {
                ecoCo2Elem.innerHTML = `<span class="text-success">Your route is already optimal! ✅</span>`;
            }

            routeMessageElem.innerHTML = message;

            if (suggestedTransport.length > 0) {
                suggestionsElem.innerHTML = `<h4>🚀 Alternative Transport Suggestions:</h4><ul>` +
                    suggestedTransport.map(t => `<li>${t}</li>`).join("") + `</ul>`;
            } else {
                suggestionsElem.innerHTML = `<span class="text-success">No alternative suggestions needed. ✅</span>`;
            }
        })
        .catch(error => {
            console.error("⚠️ Fetch Error:", error);
            routeMessageElem.innerHTML = `<span class="text-danger">❌ Failed to fetch eco-route data.</span>`;
        });
});


// 🌍 Handle Eco Route Button Click & Redirect
document.getElementById("eco-route-btn").addEventListener("click", function () {
    let start = document.getElementById("start").value;
    let end = document.getElementById("end").value;

    if (!start || !end) {
        alert("Please enter valid locations first!");
        return;
    }

    // Store in localStorage
    localStorage.setItem("startLocation", start);
    localStorage.setItem("endLocation", end);

    // Redirect to Eco Routes Page
    window.location.href = "/eco_routes_page";
});

fetch(`/eco_routes?start=${start}&end=${end}`)
    .then(response => response.json())
    .then(data => {
        console.log("🚀 Eco Route Data:", data);  // Debugging log
        if (data.error) {
            alert("❌ Error: " + data.error);
            return;
        }
        // Process and display eco routes
    })
    .catch(error => console.error("⚠️ Fetch Error:", error));
