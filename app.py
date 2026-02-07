import os
import json
from flask import Flask, jsonify, request
from flask_cors import CORS
import requests
from datetime import datetime
import numpy as np # Added for rain processing

# Initialize Flask application
app = Flask(__name__)

# IMPORTANT: Enable CORS for development. 
CORS(app)

# NOTE: Since no actual API key is provided, a placeholder is used.
# Replace this with a working OpenWeatherMap API Key for live data.
API_KEY = "aaecb797ee07005fe71878e005adca7d" 
OPENWEATHER_URL = "http://api.openweathermap.org/data/2.5/forecast"


@app.route('/api/weather/<city>', methods=['GET'])
def get_weather_forecast(city):
    """
    Fetches the 5-day/3-hour forecast data from OpenWeatherMap and processes it
    to provide a list of forecast entries for the next few days.
    (NOTE: The OpenWeatherMap API provides up to 5 days of 3-hour data)
    """
    if not API_KEY or API_KEY == "YOUR_OPENWEATHERMAP_API_KEY":
        return jsonify({"error": "API key is missing or is a placeholder. Cannot fetch live weather."}), 500

    params = {
        'q': city,
        'appid': API_KEY,
        'units': 'metric'  # Get temperature in Celsius
    }

    try:
        response = requests.get(OPENWEATHER_URL, params=params, timeout=10)
        response.raise_for_status() # Raise an exception for bad status codes
        data = response.json()
        
        forecast_list = []
        
        # OpenWeatherMap returns a list of 3-hour intervals
        for day in data.get("list", []):
            
            # OpenWeatherMap uses 'rain' dictionary key with '3h' (3-hour) data
            rain_data = day.get('rain', {})
            amount_mm = rain_data.get('3h', 0.0) # Default to 0.0 if no rain data for the period
            
            forecast_list.append({
                "date_txt": day["dt_txt"],
                "temp": round(day["main"]["temp"]),
                "humidity": day["main"]["humidity"],
                "weather_main": day["weather"][0]["main"], # e.g., 'Rain', 'Clear', 'Clouds'
                "weather_desc": day["weather"][0]["description"], # e.g., 'light rain', 'clear sky'
                "rain_prob": day.get("pop", 0.0) * 100, # Probability of precipitation (converted to percentage)
                "amount_mm": amount_mm # Precipitation amount in mm for the 3hr window
            })
            
        return jsonify({"city": city, "forecast": forecast_list})

    except requests.exceptions.HTTPError as errh:
        return jsonify({"error": f"HTTP Error: {errh}"}), 502
    except requests.exceptions.ConnectionError as errc:
        return jsonify({"error": f"Error Connecting: {errc}"}), 502
    except requests.exceptions.Timeout as errt:
        return jsonify({"error": f"Timeout Error: {errt}"}), 504
    except requests.exceptions.RequestException as err:
        return jsonify({"error": f"An error occurred: {err}"}), 500
    except Exception as e:
        # Catch all other exceptions (e.g., JSON parsing errors)
        return jsonify({"error": f"Server processing error: {str(e)}"}), 500


if __name__ == '__main__':
    # Run the server on the default port 5000, accessible from all hosts in the network
    # NOTE: The frontend (page1.tsx) is configured to call this port via http://127.0.0.1:5000/api/weather/<city>
    app.run(host='0.0.0.0', port=5000, debug=True)
