import time
import requests
from google.transit import gtfs_realtime_pb2
import psycopg
from psycopg import sql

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

def parse_vehicle_positions(feed):
    """Parses vehicle positions into a dictionary keyed by trip_id."""
    parsed_data = {}
    for entity in feed.entity:
        if entity.HasField('vehicle'):
            v = entity.vehicle
            # Use trip_id as the unique key to join later
            t_id = v.trip.trip_id
            parsed_data[t_id] = {
                "vehicle_id": v.vehicle.id,
                "route_id": v.trip.route_id,
                "lat": v.position.latitude,
                "lon": v.position.longitude,
                "bearing": v.position.bearing if v.position.HasField('bearing') else None,
                "speed": v.position.speed if v.position.HasField('speed') else None,
                "timestamp": v.timestamp,
                "occupancy": v.OccupancyStatus.Name(v.occupancy_status) if v.HasField('occupancy_status') else "UNKNOWN",
                "service_data": v.trip.start_date
            }
    return parsed_data

def parse_trip_updates(feed):
    """Extracts delays from trip updates."""
    parsed_updates = {}
    for entity in feed.entity:
        if entity.HasField('trip_update'):
            tu = entity.trip_update
            t_id = tu.trip.trip_id
            s_date = tu.trip.start_date
            
            if tu.stop_time_update:
                stu = tu.stop_time_update[0]
                predicted_time = stu.arrival.time if stu.arrival.HasField('time') else stu.departure.time
                parsed_updates[t_id] = {
                    "predicted_arrival": predicted_time,
                    "stop_id": stu.stop_id,
                    "service_date": s_date
                }
    return parsed_updates

def save_to_db(conn, vehicle_map, update_map):
    
    rows_to_insert = []
    
    for t_id, v_data in vehicle_map.items():
        # Look for a matching delay in the update_map
        update_data = update_map.get(t_id, {})
        predicted_arrival = update_data.get("predicted_arrival", 0)
        stop_id = update_data.get("stop_id", "Unknown")
        service_date = v_data.get("service_date") or update_data.get("service_date")

        rows_to_insert.append((
            v_data["timestamp"], v_data["vehicle_id"], t_id, 
            v_data["route_id"], v_data["lat"], v_data["lon"],
            v_data["bearing"], v_data["speed"], predicted_arrival, service_date,
            stop_id, v_data["occupancy"]
        ))

    conn_str = "host=db dbname=marta_analytics user=postgres password=your_password"
    
    with conn.cursor() as cur:
        insert_query = """
            INSERT INTO transit_observations (
                vehicle_timestamp, vehicle_id, trip_id, route_id, 
                latitude, longitude, bearing, speed, 
                predicted_arrival, service_date, stop_id, occupancy_status
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cur.executemany(insert_query, rows_to_insert)
        conn.commit()
    print(f"[{time.strftime('%H:%M:%S')}] Logged {len(rows_to_insert)} observations to Postgres.")

def connect_with_retry():
    conn_str = "host=db dbname=marta_analytics user=postgres password=your_password"
    for attempt in range(1, 11):
        try:
            conn = psycopg.connect(conn_str)
            print("Successfully connected to the database!")
            return conn
        except psycopg.OperationalError:
            print(f"Database not ready. Attempt {attempt}/10. Waiting 5 seconds...")
            time.sleep(5)
    
    raise Exception("Could not connect to database after 10 attempts.")

def main():
    print("MARTA Ingestor Starting...")
    
    conn = connect_with_retry()

    while True:
        try:
            if conn.closed:
                print("Connection lost. Reconnecting...")
                conn = connect_with_retry()

            vehicle_data = fetch_and_decode("vehicle_positions", FEEDS["vehicle_positions"])
            trip_data = fetch_and_decode("trip_updates", FEEDS["trip_updates"])
            
            if vehicle_data and trip_data:
                vehicle_map = parse_vehicle_positions(vehicle_data)
                update_map = parse_trip_updates(trip_data)
                save_to_db(conn, vehicle_map, update_map) 
                
                print(f"[{time.strftime('%H:%M:%S')}] Cycle complete. Waiting 30s...")
            else:
                print("Skipping cycle due to fetch error.")
        
        except psycopg.OperationalError as e:
            print(f"Database error during cycle: {e}. Attempting to reconnect...")
            conn = connect_with_retry()
        except Exception as e:
            print(f"Unexpected error: {e}")
            
        time.sleep(30)

if __name__ == "__main__":
    main()