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