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

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Load trained ML model and preprocessing tools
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

# Predefined vehicle labels for demo images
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
}

# Load environment variables
load_dotenv()
RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")
RAPIDAPI_HOST = os.getenv("RAPIDAPI_HOST")
RAPIDAPI_URL = os.getenv("RAPIDAPI_URL")

# OpenRouteService API Key
ORS_API_KEY = os.getenv("ORS_API_KEY")
client = openrouteservice.Client(key=ORS_API_KEY)

# 🔹 Number Plate Classification
def classify_number_plate(img):
    try:
        img = img.resize((128, 128))
        img_array = image.img_to_array(img) / 255.0
        img_array = np.expand_dims(img_array, axis=0)
        prediction = np.argmax(classifier_model.predict(img_array))
        return class_labels.get(prediction, None)
    except Exception as e:
        print("Classification Error:", e)
        return None

# 🔹 OCR Function with Number Plate Detection
def extract_number_plate(image):
    try:
        image = np.array(image.convert("RGB"))
        image = imutils.resize(image, width=600)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        edged = cv2.Canny(blur, 50, 200)
        contours, _ = cv2.findContours(edged, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)[:10]

        plate = None
        for contour in contours:
            approx = cv2.approxPolyDP(contour, 0.02 * cv2.arcLength(contour, True), True)
            if len(approx) == 4:
                plate = approx
                break

        if plate is None:
            return None

        x, y, w, h = cv2.boundingRect(plate)
        plate_img = gray[y:y + h, x:x + w]
        result = ocr_reader.readtext(plate_img, detail=0)
        return result[0].upper() if result else None
    except Exception as e:
        print("OCR Error:", e)
        return None

# 🚗 API: Predict CO₂ Emission
@app.route("/predict", methods=["POST"])
def predict():
    try:
        data = request.json
        numerical_features = [data['Engine Size(L)'], data['Cylinders'], data['Fuel Consumption Comb (L/100 km)']]
        categorical_features = [[data['Transmission'], data['Fuel Type']]]
        encoded_features = encoder.transform(categorical_features).toarray().flatten()
        final_features = np.concatenate([numerical_features, encoded_features]).reshape(1, -1)
        features_scaled = scaler.transform(final_features)
        co2_prediction = model.predict(features_scaled)[0]
        return jsonify({"CO2 Emissions (g/km)": round(co2_prediction, 2)})
    except Exception as e:
        return jsonify({"error": str(e)})

# 🚗 API: Real-Time CO₂ Estimation for Trips
@app.route("/route_co2", methods=["POST"])
def route_co2():
    try:
        data = request.json
        start_coords = tuple(data["start"])
        end_coords = tuple(data["end"])

        route = client.directions(
            coordinates=[start_coords, end_coords],
            profile='driving-car',
            format='geojson'
        )

        distance_m = route['features'][0]['properties']['segments'][0]['distance']
        distance_km = round(distance_m / 1000, 2)

        avg_emission_per_km = 120
        co2_emission = round(distance_km * avg_emission_per_km, 2)

        return jsonify({
            "distance_km": distance_km,
            "CO2 Emissions (g)": co2_emission
        })

    except Exception as e:
        return jsonify({"error": str(e)})

# 🚗 API: Get Eco-Friendly Routes
CO2_EMISSION_FACTORS = {
    "driving-car": 120,
    "cycling-regular": 0,
    "foot-walking": 0,
}

@app.route("/eco_routes", methods=["POST"])
def eco_routes():
    try:
        data = request.json
        start_coords = tuple(data["start"])
        end_coords = tuple(data["end"])

        modes = ["driving-car", "cycling-regular", "foot-walking"]
        routes = {}

        for mode in modes:
            try:
                route = client.directions(
                    coordinates=[start_coords, end_coords],
                    profile=mode,
                    format="geojson"
                )
                distance_m = route['features'][0]['properties']['segments'][0]['distance']
                distance_km = round(distance_m / 1000, 2)

                co2_emission = round(distance_km * CO2_EMISSION_FACTORS[mode], 2)
                routes[mode] = {"distance_km": distance_km, "co2_emission_g": co2_emission}

            except Exception as e:
                print(f"Error fetching {mode} route:", e)

        car_emission = routes.get("driving-car", {}).get("co2_emission_g", 0)
        savings = {
            "cycling-regular": car_emission - routes.get("cycling-regular", {}).get("co2_emission_g", 0),
            "foot-walking": car_emission - routes.get("foot-walking", {}).get("co2_emission_g", 0)
        }

        return jsonify({"routes": routes, "co2_savings": savings})

    except Exception as e:
        return jsonify({"error": str(e)})

# 📷 API: OCR - Extract Number Plate & Fetch Vehicle Data
@app.route("/ocr", methods=["POST"])
def ocr():
    try:
        if "image" not in request.files or request.files["image"].filename == "":
            return jsonify({"error": "No image uploaded"})

        # Read image file
        image_file = request.files["image"]
        filename = image_file.filename.upper()  # Convert to uppercase to match labels
        img = Image.open(io.BytesIO(image_file.read()))

        # Step 1️⃣: Check Predefined Labels
        if filename in vehicle_labels:
            return jsonify({"Number Plate": vehicle_labels[filename], "Source": "Predefined Labels"})

        # Step 2️⃣: Try Classification Model (`model.h5`)
        classified_number = classify_number_plate(img)
        if classified_number:
            return jsonify({"Number Plate": classified_number, "Source": "ML Model Classification"})

        # Step 3️⃣: If Classification Fails, Use OCR
        ocr_number = extract_number_plate(img)
        if ocr_number:
            return jsonify({"Number Plate": ocr_number, "Source": "OCR Extraction"})

        return jsonify({"error": "Could not detect number plate"})

    except Exception as e:
        return jsonify({"error": str(e)})


# Run Flask app
if __name__ == "__main__":
    app.run(debug=True)
