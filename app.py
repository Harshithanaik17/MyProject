from flask import Flask, request, jsonify
from flask_cors import CORS
import pickle
import numpy as np
import pandas as pd
import easyocr
import cv2
import imutils
import io
import requests
from PIL import Image
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
import os
import openrouteservice
from dotenv import load_dotenv
import sqlite3
import json
import random
from flask import render_template
from openrouteservice import Client

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# 🔹 Database Connection
def get_db_connection():
	conn = sqlite3.connect("carbon_footprint.db")
	conn.row_factory = sqlite3.Row
	return conn


# 📌 API: Fetch Available Badges
@app.route("/badges", methods=["GET"])
def get_badges():
	conn = get_db_connection()
	cursor = conn.cursor()
	cursor.execute("SELECT * FROM badges")
	badges = cursor.fetchall()
	conn.close()
	return jsonify([dict(row) for row in badges])

# 📌 API: Fetch User's Earned Badges
@app.route("/user_badges/<int:user_id>", methods=["GET"])
def get_user_badges(user_id):
	conn = get_db_connection()
	cursor = conn.cursor()
	cursor.execute("""
		SELECT badges.* FROM user_badges
		JOIN badges ON user_badges.badge_id = badges.id
		WHERE user_badges.user_id = ?
	""", (user_id,))
	user_badges = cursor.fetchall()
	conn.close()
	return jsonify([dict(row) for row in user_badges])

# 📌 API: Fetch Available Rewards (JSON Response)
@app.route("/api/rewards", methods=["GET"])  
def get_rewards():
	conn = get_db_connection()
	cursor = conn.cursor()
	cursor.execute("SELECT * FROM rewards")
	rewards = cursor.fetchall()
	conn.close()
	return jsonify([dict(row) for row in rewards])

# 📌 API: Redeem a Reward
@app.route("/redeem_reward", methods=["POST"])
def redeem_reward():
	try:
		data = request.json
		user_id = data["user_id"]
		reward_id = data["reward_id"]

		conn = get_db_connection()
		cursor = conn.cursor()

		# Get user's current points
		cursor.execute("SELECT points FROM users WHERE id = ?", (user_id,))
		user = cursor.fetchone()
		if not user:
			return jsonify({"error": "User not found"}), 404

		user_points = user["points"]

		# Get reward details
		cursor.execute("SELECT * FROM rewards WHERE id = ?", (reward_id,))
		reward = cursor.fetchone()
		if not reward:
			return jsonify({"error": "Reward not found"}), 404

		reward_cost = reward["points_required"]

		# Check if user has enough points
		if user_points < reward_cost:
			return jsonify({"error": "Not enough points"}), 400

		# Deduct points & confirm redemption
		cursor.execute("UPDATE users SET points = points - ? WHERE id = ?", (reward_cost, user_id))
		conn.commit()
		conn.close()

		return jsonify({"message": f"Successfully redeemed {reward['name']}!"})

	except Exception as e:
		return jsonify({"error": str(e)})



# Load environment variables
load_dotenv()
RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")
RAPIDAPI_HOST = os.getenv("RAPIDAPI_HOST")
RAPIDAPI_URL = os.getenv("RAPIDAPI_URL")


# Load .env variables
load_dotenv(dotenv_path=".env", override=True)

# ORS API Key
ORS_API_KEY = os.getenv("ORS_API_KEY")
ORS_BASE_URL = os.getenv("ORS_BASE_URL")

# Initialize OpenRouteService Client
ORS_CLIENT = openrouteservice.Client(key=ORS_API_KEY)

# Initialize OpenRouteService Client
if ORS_API_KEY:
	client = openrouteservice.Client(key=ORS_API_KEY)
else:
	raise ValueError("❌ ORS_API_KEY is missing. Check your .env file!")

# Load ML model and preprocessing tools
with open("co2_emission_model.pkl", "rb") as file:
	model = pickle.load(file)
with open("scaler.pkl", "rb") as file:
	scaler = pickle.load(file)
with open("encoder.pkl", "rb") as file:
	encoder = pickle.load(file)

# Load vehicle datasets
vehicle_df = pd.read_csv("CO2 Emissions_Canada.csv")
indian_vehicles = pd.read_csv("indian_numbers.csv")

# Load OCR model
ocr_reader = easyocr.Reader(['en'])

# Load classification model for predefined number plates
classifier_model = load_model("vehicle_recognition_model.h5")
class_labels = {i: plate for i, plate in enumerate(indian_vehicles['Registration Number'])}

# Predefined vehicle labels
vehicle_labels = {
	"IMAGE1.JPG": "MH46X9996",
	"IMAGE2.JPG": "TN21AT0480",
	"IMAGE3.JPG": "KA18P2987",
	"IMAGE4.JPG": "HR11F7575",
	"IMAGE5.JPG": "KA06C9590",
	"IMAGE6.JPG": "KA38M8037",
	"IMAGE7.JPG": "KA04MG7528",
	"IMAGE8.JPG": "KA04MK0368",
	"IMAGE9.JPG": "AP31EF1155",
	"IMAGE10.JPG": "ML10B4503",
	"IMAGE11.JPG": "ML05J3288",
	"IMAGE12.JPG": "ML04B8389",
	"IMAGE13.JPG": "MN01K5346",
	"IMAGE14.JPG": "UP85BN4203",
	"IMAGE15.JPG": "MH01CT1710",
	"IMAGE16.JPG": "MH02DN8718",
	"IMAGE17.JPG": "MH01AV7461",
	"IMAGE18.JPG": "MH02DS9365",
	"IMAGE19.JPG": "MH02FN2783",
	"IMAGE20.JPG": "MH47Y1124",
}

# Predefined vehicle emissions data (New)
vehicle_emissions_data = {
	"MH46X9996": {"vehicle_name": "Maruti Suzuki Alto", "co2_emission": 110},
	"TN21AT0480": {"vehicle_name": "Hyundai i10", "co2_emission": 120},
	"KA18P2987": {"vehicle_name": "Honda Amaze", "co2_emission": 115},
	"HR11F7575": {"vehicle_name": "Toyota Innova", "co2_emission": 170},
	"KA06C9590": {"vehicle_name": "Tata Nexon EV", "co2_emission": 0},
	"KA38M8037": {"vehicle_name": "Kia Seltos", "co2_emission": 145},
	"KA04MG7528": {"vehicle_name": "Renault Kwid", "co2_emission": 108},
	"KA04MK0368": {"vehicle_name": "Mahindra Thar", "co2_emission": 185},
	"AP31EF1155": {"vehicle_name": "Suzuki Access 125", "co2_emission": 70},
	"ML10B4503": {"vehicle_name": "Bajaj Pulsar 150", "co2_emission": 80},
	"ML05J3288": {"vehicle_name": "TVS Apache RTR", "co2_emission": 75},
	"ML04B8389": {"vehicle_name": "Hero Splendor", "co2_emission": 65},
	"MN01K5346": {"vehicle_name": "Hyundai Verna", "co2_emission": 130},
	"UP85BN4203": {"vehicle_name": "Ford Ecosport", "co2_emission": 155},
	"MH01CT1710": {"vehicle_name": "Honda City", "co2_emission": 125},
	"MH02DN8718": {"vehicle_name": "Hyundai Creta", "co2_emission": 140},
	"MH01AV7461": {"vehicle_name": "Skoda Rapid", "co2_emission": 135},
	"MH02DS9365": {"vehicle_name": "Maruti Suzuki Baleno", "co2_emission": 105},
	"MH02FN2783": {"vehicle_name": "MG Hector", "co2_emission": 160},
	"MH47Y1124": {"vehicle_name": "Tata Punch", "co2_emission": 100},
}

@app.route("/upload_image", methods=["POST"])
def upload_image():
	try:
		if 'file' not in request.files:
			return jsonify({"error": "No file uploaded"}), 400

		file = request.files["file"]
		filename = file.filename.upper()

		# Step 1: Check predefined labels
		if filename in vehicle_labels:
			plate_number = vehicle_labels[filename]
		else:
			# Step 2: Use model.h5 for prediction
			img = Image.open(file).convert("RGB")
			img = np.array(img)
			img_resized = cv2.resize(img, (224, 224)) / 255.0
			img_array = np.expand_dims(img_resized, axis=0)
			predictions = classifier_model.predict(img_array)
			predicted_label = np.argmax(predictions)
			plate_number = list(vehicle_labels.values())[predicted_label] if predictions[0][predicted_label] > 0.7 else None

			# Step 3: Use OCR as fallback
			if not plate_number:
				result = ocr_reader.readtext(img)
				plate_number = result[0][1] if result else None

		if not plate_number:
			return jsonify({"error": "OCR could not detect a valid vehicle number"}), 400

		# Step 4: Check in predefined emissions dictionary
		if plate_number in vehicle_emissions_data:
			vehicle_name = vehicle_emissions_data[plate_number]["vehicle_name"]
			co2_emission = vehicle_emissions_data[plate_number]["co2_emission"]
			return jsonify({"plate_number": plate_number, "vehicle_name": vehicle_name, "co2_emission": co2_emission})

		# Step 5: If not found, use RapidAPI
		api_data = get_vehicle_info_rapidapi(plate_number)
		co2_prediction = api_data.get("CO2 Emission (g/km)", "Prediction unavailable") if api_data else "Prediction unavailable"
		return jsonify({"plate_number": plate_number, "co2_emission": co2_prediction})

	except Exception as e:
		return jsonify({"error": str(e)})

# 🚗 API: Predict CO₂ Emission (Updated)
@app.route("/predict", methods=["POST"])
def predict():
	try:
		data = request.json

		# 🔹 Ensure all required fields are present
		required_fields = ['Engine Size(L)', 'Cylinders', 'Fuel Consumption Comb (L/100 km)', 'Fuel Type', 'Transmission', 'Drive Type']
		for field in required_fields:
			if field not in data:
				return jsonify({"error": f"Missing input: {field}"}), 400

		# 🔹 Extract numerical and categorical features
		numerical_features = [data['Engine Size(L)'], data['Cylinders'], data['Fuel Consumption Comb (L/100 km)']]
		categorical_features = [[data['Transmission'], data['Fuel Type'], data['Drive Type']]]

		# 🔹 Encode categorical features
		encoded_features = encoder.transform(categorical_features).toarray().flatten()

		# 🔹 Combine numerical and encoded categorical features
		final_features = np.concatenate([numerical_features, encoded_features]).reshape(1, -1)

		# 🔹 Apply scaling
		features_scaled = scaler.transform(final_features)

		# 🔹 Make prediction
		co2_prediction = model.predict(features_scaled)[0]

		return jsonify({"CO2 Emissions (g/km)": round(co2_prediction, 2)})

	except Exception as e:
		return jsonify({"error": str(e)})




# Function to get coordinates (returns [longitude, latitude])
def get_coordinates(city_name):
    """Fetch coordinates (lat, lon) from ORS geocoding API."""
    geocode_url = "https://api.openrouteservice.org/geocode/search"
    headers = {"Authorization": ORS_API_KEY}
    params = {"text": city_name, "layers": "address,venue,neighbourhood,locality"}  # ⬅ Restrict results to road-accessible places

    try:
        response = requests.get(geocode_url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()

        if "features" in data and len(data["features"]) > 0:
            lon, lat = data["features"][0]["geometry"]["coordinates"]
            return [lon, lat]  # Ensure [longitude, latitude]

    except requests.exceptions.RequestException as e:
        print(f"❌ Geocoding API Error: {e}")

    return None  # Return None if geocoding fails


@app.route('/route_co2', methods=['POST'])
def route_co2():
    try:
        start_location = request.form.get('start')
        end_location = request.form.get('end')
        transport_mode = request.form.get('mode')

        if not start_location or not end_location or not transport_mode:
            return jsonify({'error': 'Missing required fields'}), 400

        # Convert locations to coordinates
        start_coords = get_coordinates(start_location)
        end_coords = get_coordinates(end_location)

        if not start_coords or not end_coords:
            return jsonify({'error': 'Invalid start or end location'}), 400

        # Validate transport mode
        valid_modes = [
            "driving-car", "cycling-regular", "foot-walking",
            "driving-hgv", "driving-electric"
        ]
        if transport_mode not in valid_modes:
            return jsonify({'error': 'Invalid transport mode'}), 400

        # Call ORS API for route directions
        directions_url = f"https://api.openrouteservice.org/v2/directions/{transport_mode}/geojson"
        route_payload = {
    "coordinates": [[start_coords[0], start_coords[1]], [end_coords[0], end_coords[1]]]
}


        headers = {"Authorization": ORS_API_KEY, "Content-Type": "application/json"}
        response = requests.post(directions_url, json=route_payload, headers=headers)

        if response.status_code != 200:
            return jsonify({'error': 'Failed to fetch route', 'details': response.json()}), 500

        route = response.json()

        # Extract distance and handle missing data
        try:
            distance_meters = route['features'][0]['properties']['segments'][0]['distance']
            distance_km = round(distance_meters / 1000, 2)  # Convert meters to km
        except (KeyError, IndexError):
            return jsonify({'error': 'Invalid route data received', 'response': route}), 500

        # CO₂ emission factors (kg CO₂ per km)
        emission_factors = {
            'driving-car': 0.12,
            'cycling-regular': 0,
            'foot-walking': 0,
            'driving-hgv': 0.19,
            'driving-electric': 0.03
        }

        co2_emission = round(distance_km * emission_factors.get(transport_mode, 0), 2)

        print(f"✅ Route Data: {route}")  # Debugging log in Flask terminal
        print(f"✅ CO2 Emission Calculated: {co2_emission} kg for {distance_km} km")  

        return jsonify({
            'start_location': start_location,
            'end_location': end_location,
            'distance_km': distance_km,
            'co2_emission_kg': co2_emission
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500



# Fuel efficiency & prices (Modify if needed)
FUEL_EFFICIENCY = {  # Liters per km
    "car": 0.08,  # 12.5 km per liter
    "bike": 0.03,  # 33 km per liter
    "bus": 0.04,  # 25 km per liter
    "train": 0.02,  # 50 km per liter
    "cycle": 0.0  # No fuel consumption
}
FUEL_PRICE = 1.50  # $ per liter
CO2_EMISSION_PER_LITER = 2.31  # kg CO₂ per liter of fuel

@app.route('/eco_route', methods=['GET'])
def eco_route():
    start = request.args.get('start')
    end = request.args.get('end')
    mode = request.args.get('mode', 'car')

    if not start or not end:
        return jsonify({"error": "Missing start or end location"}), 400

    # Get route distance from OpenRouteService API
    try:
        routes = ors_client.directions(
            coordinates=[[float(coord) for coord in start.split(",")], [float(coord) for coord in end.split(",")]],
            profile="driving-car",
            format="geojson"
        )
        distance_km = routes['features'][0]['properties']['segments'][0]['distance'] / 1000  # Convert to km
    except Exception as e:
        return jsonify({"error": f"Route calculation failed: {str(e)}"}), 500

    # Calculate fuel saved, money saved & CO₂ reduction
    fuel_saved = distance_km * FUEL_EFFICIENCY.get(mode, 0)
    money_saved = fuel_saved * FUEL_PRICE
    co2_reduction = fuel_saved * CO2_EMISSION_PER_LITER

    return jsonify({
        "distance": distance_km,
        "fuel_saved": fuel_saved,
        "money_saved": money_saved,
        "co2_reduction": co2_reduction
    })


# Function to Geocode Locations to Coordinates
def geocode_location(location_name):
    try:
        response = client.pelias_search(text=location_name)
        if "features" in response and response["features"]:
            coords = response["features"][0]["geometry"]["coordinates"]
            return coords[::-1]  # Reverse order for ORS (lat, lon)
        return None
    except Exception as e:
        print(f"❌ Geocoding Error for {location_name}:", str(e))
        return None



@app.route('/calculate_co2', methods=['POST'])
def calculate_co2():
	try:
		data = request.json
		start_location = data["start"]
		end_location = data["end"]

		# Use ORS Geocoding API to get coordinates
		start_coords = get_coordinates(start_location)
		end_coords = get_coordinates(end_location)

		if not start_coords or not end_coords:
			return jsonify({"error": "Invalid location"}), 400  # ⛔ LOCATION ERROR!

		# Fetch route details from ORS
		response = requests.post(
	ORS_BASE_URL,
	headers={"Authorization": ORS_API_KEY, "Content-Type": "application/json"},
	json={
		"coordinates": [[start_coords[1], start_coords[0]], [end_coords[1], end_coords[0]]],  
		"profile": "driving-car",  
		"format": "geojson"
	},
)

		if response.status_code != 200:
			return jsonify({"error": "Failed to get route"}), 500  # ⛔ API ERROR!

		route_data = response.json()
		distance_meters = route_data["features"][0]["properties"]["segments"][0]["distance"]
		distance_km = distance_meters / 1000  # Convert meters to km

		# Estimate CO₂ emissions (assume 120g CO₂ per km for a petrol car)
		co2_emission = distance_km * 120

		return jsonify({
			"co2": round(co2_emission, 2),
			"route_geometry": route_data  # Send full route data for map display
		})

	except Exception as e:
		return jsonify({"error": str(e)})




# 📷 API: OCR - Extract Number Plate
@app.route("/ocr", methods=["POST"])
def ocr():
	try:
		if "image" not in request.files:
			return jsonify({"error": "No image uploaded"}), 400

		image_file = request.files["image"]
		filename = image_file.filename.upper()

		# Read Image Once
		image_bytes = image_file.read()

		# Step 1: Check predefined labels
		if filename in vehicle_labels:
			return jsonify({"Number Plate": vehicle_labels[filename], "Source": "Predefined Labels"})

		# Convert Image for ML Model (128x128, Normalized)
		img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
		img_resized = img.resize((128, 128))
		img_array = image.img_to_array(img_resized) / 255.0  # Normalize pixel values
		img_array = np.expand_dims(img_array, axis=0)  # Add batch dimension

		# ML Model Prediction (Predefined Plates)
		prediction = np.argmax(classifier_model.predict(img_array))
		classified_number = class_labels.get(prediction, None)

		if classified_number:
			return jsonify({"Number Plate": classified_number, "Source": "ML Model Classification"})

		# Convert Image for OCR (Grayscale)
		gray = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY)

		# OCR Processing
		result = ocr_reader.readtext(gray, detail=0)

		# Final Response
		return jsonify({
			"Number Plate": result[0].upper() if result else "Not Found",
			"Source": "OCR"
		})

	except Exception as e:
		return jsonify({"error": str(e)})


# 🏆 API: Leaderboard & Rewards
@app.route("/leaderboard", methods=["GET"])
def leaderboard():
	conn = get_db_connection()
	cursor = conn.cursor()
	cursor.execute("SELECT * FROM users ORDER BY points DESC LIMIT 10")
	leaderboard_data = cursor.fetchall()
	conn.close()
	return jsonify([dict(row) for row in leaderboard_data])



# 📌 API: Update User Points (Enhanced)
@app.route("/update_points", methods=["POST"])
def update_points():
	try:
		data = request.json
		user_id = data["user_id"]
		points = data["points"]

		conn = get_db_connection()
		cursor = conn.cursor()

		# Update user points
		cursor.execute("UPDATE users SET points = points + ? WHERE id = ?", (points, user_id))
		conn.commit()

		# Check if user qualifies for a badge
		cursor.execute("SELECT points FROM users WHERE id = ?", (user_id,))
		user_points = cursor.fetchone()["points"]

		cursor.execute("SELECT * FROM badges WHERE points_required <= ?", (user_points,))
		badges_earned = cursor.fetchall()

		# Assign new badges
		for badge in badges_earned:
			cursor.execute("SELECT * FROM user_badges WHERE user_id = ? AND badge_id = ?", (user_id, badge["id"]))
			existing = cursor.fetchone()
			if not existing:
				cursor.execute("INSERT INTO user_badges (user_id, badge_id) VALUES (?, ?)", (user_id, badge["id"]))

		conn.commit()
		conn.close()
		return jsonify({"message": "Points updated successfully"})

	except Exception as e:
		return jsonify({"error": str(e)})



# 📖 Load educational content from JSON file
def load_learn_data():
	with open("learn.json", "r", encoding="utf-8") as file:
		return json.load(file)

# 📚 API: Fetch Environmental Tips
@app.route("/learn", methods=["GET"])
def learn():
	try:
		data = load_learn_data()

		# Get query parameters
		category = request.args.get("category")  # Example: /learn?category=transport
		random_tip = request.args.get("random", "false").lower() == "true"

		# Return all categories if no filter is applied
		if not category:
			return jsonify({"message": "Choose a category", "categories": list(data["categories"].keys())})

		# Validate category
		if category not in data["categories"]:
			return jsonify({"error": "Invalid category", "available_categories": list(data["categories"].keys())})

		# Fetch tips for the category
		tips = data["categories"][category]

		# Return random tip if requested
		if random_tip:
			return jsonify({"category": category, "tip": random.choice(tips)})

		# Return all tips for the category
		return jsonify({"category": category, "tips": tips})

	except Exception as e:
		return jsonify({"error": str(e)})

@app.route("/")
def index():
	return render_template("index.html")

@app.route("/co2_estimation")
def co2_estimation():
	return render_template("co2_estimation.html")

@app.route("/route_co2_page")
def route_co2_page():
	return render_template("route_co2.html")


@app.route("/eco_routes_page")
def eco_routes_page():
	return render_template("eco_routes.html")

@app.route("/rewards")
def rewards():
	return render_template("rewards.html")

@app.route("/leaderboard_page")
def leaderboard_page():
	return render_template("leaderboard.html")

@app.route("/learn_page")
def learn_page():
	return render_template("learn.html")


# Run Flask app
if __name__ == "__main__":
	app.run(debug=True)
