async function getTrafficData() {

    const response = await fetch(
        "http://127.0.0.1:5000/api/traffic"
    );

    const data = await response.json();

    document.getElementById("totalVehicles").innerText =
        data.total_vehicles;

    document.getElementById("density").innerText =
        data.density;
}

setInterval(getTrafficData, 2000);
getTrafficData();