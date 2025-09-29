# Public AMG DMA Chart Tool

### This tool is utilized by AMG to consolidate and visualize the performance of singles based
### on the number of designated marketing areas (DMAs/cities) they are charting in.
### The official version utilizes queries and a login to Warner Music Group's official Snowflake
### warehouse. All corporate schema and secret-level data is hidden for public demonstration.

## Setup Instructions

### 1. Install requirements.txt

### 2. *optional* Adjust desired email in dma_chart.py for Streamlit app display

### 3. Create .streamlit folder and secrets.toml file and add login credentials into Snowflake.

### 4. Replace empty string queries in dma_charts.py files with SQL logic to collect the
### desired KPIs (these were scrubbed for company-schema privacy reasons).

### 5. Run main in dma_charts.py module.
