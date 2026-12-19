# MARTA Reliability Analytics

A containerized data engineering and analytics pipeline for tracking and visualizing the reliability of **MARTA** (Metropolitan Atlanta Rapid Transit Authority) transit services. 

This project ingests real-time transit data via a Python service, stores it alongside static GTFS schedule data in a relational database, and visualizes on-time performance and reliability metrics in Power BI.

---

## Project Structure

```text
MARTA-Reliability-main/
├── db/
│   ├── init.sql              # Database schema initialization & setup script
│   └── stop_times.txt        # Static GTFS schedule data (~101 MB)
├── ingestor/
│   ├── Dockerfile            # Container definition for the Python ingestor
│   ├── ingestor.py           # Real-time data ingestion script
│   └── requirements.txt      # Python dependencies
├── docker-compose.yml        # Multi-container orchestration (DB + Ingestor)
├── marta_reliability.pbix    # Power BI Desktop dashboard
└── .gitignore
```

---

## Prerequisites

Before running this project, ensure you have the following installed:

* **Docker** and **Docker Compose**
* **Power BI Desktop** (Windows, required to open and refresh `marta_reliability.pbix`)
* **MARTA API Key** *(if required by your real-time endpoint in `ingestor.py`)*

---

## Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/[your-username]/MARTA-Reliability.git
cd MARTA-Reliability
```

### 2. Configure Environment Variables
If your `docker-compose.yml` or `ingestor.py` relies on environment variables (such as database credentials or a MARTA API key), create a `.env` file in the root directory:

```env
# Example configuration — update to match your docker-compose.yml
DB_HOST=db
DB_PORT=5432
DB_NAME=marta_reliability
DB_USER=postgres
DB_PASSWORD=your_password
MARTA_API_KEY=your_api_key_here
```

### 3. Launch the Pipeline
Build and start the database and ingestion service using Docker Compose:

```bash
docker-compose up -d --build
```

On the first run, the database container will execute `db/init.sql` to create the necessary tables and load the static GTFS schedule data (`db/stop_times.txt`). 

> **Note:** Because `stop_times.txt` is ~101 MB, initial database seeding may take a minute or two depending on your hardware.

### 4. Verify Ingestion
Check the logs of the ingestor container to confirm data is being collected:

```bash
docker-compose logs -f ingestor
```

---

## Power BI Dashboard

The `marta_reliability.pbix` file contains pre-built visualizations for analyzing MARTA service reliability.

1. Open `marta_reliability.pbix` in **Power BI Desktop**.
2. Go to **Transform data** > **Data source settings** to verify the database connection points to your local Docker container (`localhost:[PORT]`).
3. Click **Refresh** to pull the latest ingested data into the report.

---

## Stopping the Project

To stop the running containers without deleting your collected data:
```bash
docker-compose down
```

To stop the containers **and** remove the database volume (resetting all data):
```bash
docker-compose down -v
```

---

## Data Sources
* **MARTA GTFS Static Feed** (`stop_times.txt`)
* **MARTA Real-Time API** (ingested via `ingestor/ingestor.py`)