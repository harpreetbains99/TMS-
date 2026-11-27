from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

traffic_data = {
    "total_vehicles": 0,
    "cars": 0,
    "bikes": 0,
    "buses": 0,
    "trucks": 0,
    "density": "Low",
    "status": "Normal"
}

@app.route("/")
def home():
    return "Traffic Monitoring Backend Running!"

@app.route("/api/traffic")
def get_traffic():
    return jsonify(traffic_data)

@app.route("/api/status")
def status():
    return jsonify({"status": "Server Running"})

if __name__ == "__main__":
    app.run(debug=True)