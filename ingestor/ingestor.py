import os
import time
import requests
from google.transit import gtfs_realtime_pb2

FEEDS = {
    "vehicle_positions": "https://gtfs-rt.itsmarta.com/TMGTFSRealTimeWebService/vehicle/vehiclepositions.pb",
    "trip_updates": "https://gtfs-rt.itsmarta.com/TMGTFSRealTimeWebService/tripupdate/tripupdates.pb"
}

def fetch_and_decode(feed_name, url):
    """
    Fetches binary Protobuf data and decodes it into a Python object.
    """
    start_time = time.perf_counter()

    try:
        response = requests.get(url)
        response.raise_for_status()

        feed = gtfs_realtime_pb2.FeedMessage()
        feed.ParseFromString(response.content)

        latency_ms = (time.perf_counter() - start_time) * 1000
        print(f"[{time.strftime('%H:%M:%S')}] {feed_name.upper()}: "
              f"Decoded {len(feed.entity)} entities in {latency_ms:.2f}ms")

        return feed
    except requests.exceptions.RequestException as e:
        print(f"Network Error fetching {feed_name}: {e}")
    except Exception as e:
        print(f"Decoding Error for {feed_name}: {e}")
    return None

def main():
    print("MARTA Ingestor Starting...")

    while True:
        vehicle_data = fetch_and_decode("vehicle_positions", FEEDS["vehicle_positions"])
        trip_data = fetch_and_decode("trip_updates", FEEDS["trip_updates"])
        
        if vehicle_data and trip_data:
            print(f"---> Sync successful. Ready for DB processing.")

        time.sleep(30)

if __name__ == "__main__":
    main()