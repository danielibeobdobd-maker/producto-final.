from flask import Flask, render_template, request
import requests
from datetime import datetime

app = Flask(__name__)

# Configuración de APIs
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

@app.route('/')
def index():
    return render_template('index.html', weather_data=None, location_name=None)

@app.route('/weather', methods=['POST'])
def get_weather():
    location = request.form.get('location', '').strip()
    
    if not location:
        return render_template('index.html', error="Por favor ingresa una ubicación", weather_data=None)
    
    # 1. Obtener coordenadas de la ubicación usando OpenStreetMap (Nominatim)
    headers = {
        'User-Agent': 'WeatherApp/1.0'  # Nominatim requiere un User-Agent
    }
    
    params = {
        'q': location,
        'format': 'json',
        'limit': 1
    }
    
    try:
        # Buscar coordenadas
        geo_response = requests.get(NOMINATIM_URL, params=params, headers=headers)
        geo_response.raise_for_status()
        
        geo_data = geo_response.json()
        
        if not geo_data:
            return render_template('index.html', error="No se encontró la ubicación", weather_data=None)
        
        # Extraer coordenadas
        lat = geo_data[0]['lat']
        lon = geo_data[0]['lon']
        location_name = geo_data[0]['display_name']
        
        # 2. Obtener datos meteorológicos de Open-Meteo
        weather_params = {
            'latitude': lat,
            'longitude': lon,
            'current': ['temperature_2m', 'relative_humidity_2m', 'apparent_temperature', 
                       'precipitation', 'weather_code', 'wind_speed_10m', 'wind_direction_10m'],
            'timezone': 'auto'
        }
        
        weather_response = requests.get(OPEN_METEO_URL, params=weather_params)
        weather_response.raise_for_status()
        
        weather_data = weather_response.json()
        
        # Procesar datos para la plantilla
        processed_data = {
            'temperature': weather_data['current']['temperature_2m'],
            'feels_like': weather_data['current']['apparent_temperature'],
            'humidity': weather_data['current']['relative_humidity_2m'],
            'precipitation': weather_data['current']['precipitation'],
            'wind_speed': weather_data['current']['wind_speed_10m'],
            'wind_direction': weather_data['current']['wind_direction_10m'],
            'weather_code': weather_data['current']['weather_code'],
            'weather_description': get_weather_description(weather_data['current']['weather_code']),
            'weather_icon': get_weather_icon(weather_data['current']['weather_code']),
            'units': weather_data['current_units']
        }
        
        return render_template('index.html', 
                             weather_data=processed_data, 
                             location_name=location_name,
                             error=None)
    
    except requests.exceptions.RequestException as e:
        return render_template('index.html', 
                             error=f"Error al obtener datos: {str(e)}", 
                             weather_data=None)

def get_weather_description(code):
    """Convierte el código WMO a descripción en español"""
    weather_codes = {
        0: "Cielo despejado",
        1: "Mayormente despejado",
        2: "Parcialmente nublado",
        3: "Nublado",
        45: "Niebla",
        48: "Niebla con escarcha",
        51: "Llovizna ligera",
        53: "Llovizna moderada",
        55: "Llovizna densa",
        61: "Lluvia ligera",
        63: "Lluvia moderada",
        65: "Lluvia intensa",
        71: "Nevada ligera",
        73: "Nevada moderada",
        75: "Nevada intensa",
        77: "Granos de nieve",
        80: "Chubascos de lluvia ligeros",
        81: "Chubascos de lluvia moderados",
        82: "Chubascos de lluvia violentos",
        85: "Chubascos de nieve ligeros",
        86: "Chubascos de nieve intensos",
        95: "Tormenta eléctrica",
        96: "Tormenta con granizo ligero",
        99: "Tormenta con granizo intenso"
    }
    return weather_codes.get(code, "Condición desconocida")

def get_weather_icon(code):
    """Asigna un ícono basado en el código del clima"""
    if code == 0:
        return "☀️"
    elif code in [1, 2]:
        return "⛅"
    elif code == 3:
        return "☁️"
    elif code in [45, 48]:
        return "🌫️"
    elif code in [51, 53, 55, 61, 63, 65, 80, 81, 82]:
        return "🌧️"
    elif code in [71, 73, 75, 77, 85, 86]:
        return "🌨️"
    elif code in [95, 96, 99]:
        return "⛈️"
    else:
        return "🌡️"

if __name__ == '__main__':
    app.run(debug=True)