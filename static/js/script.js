// 🌍 Constants for Fuel, CO₂ Emission, and Cost Calculations
const FUEL_EFFICIENCY = {
    car: 15,    // km per liter (petrol)
    bike: 40,   // km per liter (petrol)
    bus: 4,     // km per liter (diesel)
    cycle: 0,   // No fuel required
    train: 20   // km per liter (diesel or electric equivalent)
};

const FUEL_PRICE = {
    petrol: 100, // ₹ per liter
    diesel: 90   // ₹ per liter
};

const CO2_EMISSION = {
    petrol: 2.3, // kg per liter
    diesel: 2.7  // kg per liter
};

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
    let intervalId = null;

    function updateCO2Counter() {
        co2Value += Math.random() * 0.05;
        co2Counter.innerText = co2Value.toFixed(3) + " ppm";
    }

    function toggleCO2Counter(state) {
        if (state === "start" && !intervalId) {
            intervalId = setInterval(updateCO2Counter, 3000);
        } else if (state === "stop") {
            clearInterval(intervalId);
            intervalId = null;
        }
    }

    document.addEventListener("visibilitychange", () => {
        toggleCO2Counter(document.visibilityState === "visible" ? "start" : "stop");
    });

    toggleCO2Counter("start");
}

// 🚗 CO₂ Estimation Calculation (Manual Entry)
const estimateBtn = document.getElementById("estimate-btn");

if (estimateBtn) {
    estimateBtn.addEventListener("click", () => {
        let engineSize = parseFloat(document.getElementById("engine-size").value);
        let fuelType = document.getElementById("fuel-type").value;
        let co2Emission = fuelType === "petrol" ? engineSize * 2.3 : fuelType === "diesel" ? engineSize * 2.7 : 0;

        document.getElementById("co2-result").innerHTML = `Estimated CO₂: <strong>${co2Emission.toFixed(2)} g/km</strong>`;
        document.getElementById("co2-result-box").classList.remove("d-none");
    });
}

// 📥 Upload Image & Send to Backend
const uploadImage = document.getElementById("upload-image");

if (uploadImage) {
    uploadImage.addEventListener("change", function () {
        let file = this.files[0];
        if (!file) return;

        let reader = new FileReader();
        reader.onload = (e) => {
            document.getElementById("image-preview").src = e.target.result;
            document.getElementById("image-preview").classList.remove("d-none");
        };
        reader.readAsDataURL(file);

        let formData = new FormData();
        formData.append("file", file);

        fetch("/upload_image", { method: "POST", body: formData })
            .then(response => response.ok ? response.json() : Promise.reject(`HTTP error! Status: ${response.status}`))
            .then(data => {
                if (data.plate_number) {
                    document.getElementById("co2-result").innerHTML = `✅ Vehicle Plate Detected: <strong>${data.plate_number}</strong>`;
                    
                    // If vehicle name & emission are present, show them
                    if (data.vehicle_name && data.co2_emission) {
                        document.getElementById("vehicle-name").innerHTML = `🚗 Vehicle: <strong>${data.vehicle_name}</strong>`;
                        document.getElementById("co2-per-km").innerHTML = `🌿 CO₂ Emission: <strong>${data.co2_emission} g/km</strong>`;
                    } else {
                        document.getElementById("vehicle-name").innerHTML = "ℹ️ Vehicle details not found.";
                        document.getElementById("co2-per-km").innerHTML = "";
                    }
                } else {
                    document.getElementById("co2-result").innerHTML = "❌ Failed to detect vehicle number.";
                }
            
                document.getElementById("co2-result-box").classList.remove("d-none");
            })            
            .catch(error => {
                console.error("❌ Upload Error:", error);
                document.getElementById("co2-result").innerHTML = "⚠️ Error processing image.";
            });
    });
}

// 🏆 Green Rewards Points System
function updateGreenPoints(points) {
    let greenPoints = parseInt(localStorage.getItem("greenPoints")) || 0;
    localStorage.setItem("greenPoints", greenPoints + points);
    document.getElementById("user-points").innerText = greenPoints + points;
}

// 📖 Educational Page - Interactive Infographic
document.querySelectorAll(".learn-section").forEach(section => {
    section.addEventListener("click", () => section.classList.toggle("expanded"));
});

// 🔄 Tab Switching for Manual Entry & Upload Image
function showTab(tab, event) {
    document.querySelectorAll(".tab-content, .tab-btn").forEach(el => el.classList.remove("active"));
    document.getElementById(tab).classList.add("active");
    event.currentTarget.classList.add("active");
}

// 🎬 On Page Load
window.onload = () => AOS.init();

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


// 🌍 Function to Calculate Savings when Switching Transport Modes
function calculateSavings(distance, selectedMode) {
    if (!distance || distance <= 0) return;

    let fuelUsed = {};
    let cost = {};
    let co2Emissions = {};

    // Calculate values for each transport mode
    Object.keys(FUEL_EFFICIENCY).forEach(mode => {
        if (FUEL_EFFICIENCY[mode] > 0) {
            let fuelType = mode === "bus" || mode === "train" ? "diesel" : "petrol";
            fuelUsed[mode] = distance / FUEL_EFFICIENCY[mode]; // Liters of fuel used
            cost[mode] = fuelUsed[mode] * FUEL_PRICE[fuelType]; // Cost in ₹
            co2Emissions[mode] = fuelUsed[mode] * CO2_EMISSION[fuelType]; // CO₂ in kg
        } else {
            fuelUsed[mode] = 0;
            cost[mode] = 0;
            co2Emissions[mode] = 0;
        }
    });

    // Get savings compared to selected mode
    let savedFuel = fuelUsed["car"] - fuelUsed[selectedMode];
    let savedMoney = cost["car"] - cost[selectedMode];
    let savedCO2 = co2Emissions["car"] - co2Emissions[selectedMode];

    // Update UI with calculated values
    document.getElementById("moneySaved").innerHTML = savedMoney.toFixed(2) + " ₹";
    document.getElementById("fuelSaved").innerHTML = savedFuel.toFixed(2) + " L";
    document.getElementById("co2Reduction").innerHTML = savedCO2.toFixed(2) + " kg";
}


const ecoRouteBtn = document.getElementById("eco-route-btn");

if (ecoRouteBtn) {
    ecoRouteBtn.addEventListener("click", async () => {
        let startLocation = document.getElementById("start-location").value;
        let endLocation = document.getElementById("end-location").value;

        if (!startLocation || !endLocation) {
            alert("⚠️ Please enter start and end locations.");
            return;
        }

        document.getElementById("eco-route-result").innerHTML = "⏳ Finding green routes...";

        try {
            let response = await fetch("/eco_routes", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ start: startLocation, end: endLocation }),
            });

            if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);

            let data = await response.json();

            if (data.routes.length > 0) {
                let routesHTML = data.routes.map(route => `
                    <div class="eco-route">
                        🛣 Route: <strong>${route.name}</strong>
                        <br>🌱 CO₂ Reduction: <strong>${route.co2_savings} g</strong>
                    </div>
                `).join("");

                document.getElementById("eco-route-result").innerHTML = routesHTML;
            } else {
                document.getElementById("eco-route-result").innerHTML = "✅ No better route found. You're already on the greenest path!";
            }
        } catch (error) {
            console.error("❌ Eco Route Error:", error);
            document.getElementById("eco-route-result").innerHTML = "⚠️ Error fetching eco routes.";
        }
    });
    document.getElementById("transportMode").addEventListener("change", function () {
        let selectedMode = this.value;
        let distance = parseFloat(document.getElementById("distanceValue").innerText); // Extract distance
    
        calculateSavings(distance, selectedMode);
    });    
}

// 🏆 Leaderboard Fetch & Display
const leaderboardTable = document.getElementById("leaderboard-table");

if (leaderboardTable) {
    async function fetchLeaderboard() {
        try {
            let response = await fetch("/leaderboard");
            if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);

            let data = await response.json();
            let leaderboardHTML = data.map((user, index) => `
                <tr>
                    <td>${index + 1}</td>
                    <td>${user.name}</td>
                    <td>${user.points} pts</td>
                </tr>
            `).join("");

            leaderboardTable.innerHTML = leaderboardHTML;
        } catch (error) {
            console.error("❌ Leaderboard Error:", error);
            leaderboardTable.innerHTML = "<tr><td colspan='3'>⚠️ Error loading leaderboard.</td></tr>";
        }
    }

    fetchLeaderboard();
}

// 🛠 Transport Mode Recommendation
const recommendBtn = document.getElementById("recommend-btn");

if (recommendBtn) {
    recommendBtn.addEventListener("click", async () => {
        let distance = parseFloat(document.getElementById("distance").value);
        let passengers = parseInt(document.getElementById("passengers").value);

        if (isNaN(distance) || isNaN(passengers) || distance <= 0 || passengers <= 0) {
            alert("⚠️ Enter valid distance and passenger count.");
            return;
        }

        document.getElementById("recommend-result").innerHTML = "⏳ Calculating best mode...";

        try {
            let response = await fetch("/recommend_transport", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ distance, passengers }),
            });

            if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);

            let data = await response.json();

            document.getElementById("recommend-result").innerHTML = `
                ✅ Recommended: <strong>${data.best_mode}</strong>
                <br>🌍 CO₂ Savings: <strong>${data.savings} g</strong>
            `;
        } catch (error) {
            console.error("❌ Recommendation Error:", error);
            document.getElementById("recommend-result").innerHTML = "⚠️ Error fetching recommendation.";
        }
    });
}

// 📈 CO₂ Chart Visualization (Chart.js)
const co2ChartCanvas = document.getElementById("co2-chart");

if (co2ChartCanvas) {
    async function loadCO2Chart() {
        try {
            let response = await fetch("/co2_data");
            if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);

            let data = await response.json();
            let ctx = co2ChartCanvas.getContext("2d");

            new Chart(ctx, {
                type: "bar",
                data: {
                    labels: data.labels,
                    datasets: [{
                        label: "CO₂ Emissions (g)",
                        data: data.values,
                        backgroundColor: "rgba(54, 162, 235, 0.5)",
                        borderColor: "rgba(54, 162, 235, 1)",
                        borderWidth: 1
                    }]
                },
                options: { responsive: true }
            });
        } catch (error) {
            console.error("❌ CO₂ Chart Error:", error);
        }
    }

    loadCO2Chart();
}

// 🎉 Final Touch: Smooth Scrolling
document.querySelectorAll("a[href^='#']").forEach(anchor => {
    anchor.addEventListener("click", (e) => {
        e.preventDefault();
        let target = document.querySelector(anchor.getAttribute("href"));
        if (target) {
            target.scrollIntoView({ behavior: "smooth" });
        }
    });
});

// 🎬 Initialize on Load
window.onload = () => {
    AOS.init(); // Animate on Scroll Init
};
