import json

# Read the visualization script
with open('opensky_visualization.py', 'r') as f:
    code = f.read()

# Split into logical sections
sections = [
    ("# Import libraries", "print('✓ Libraries loaded')"),
    ("# Helper Functions", "print('✓ Helper functions defined')"),
    ("# 1. Fetch Flight Operations Data", "print(\"DATA FETCH COMPLETE\")"),
    ("# VISUALIZATIONS", "print(\"VISUALIZATION COMPLETE!\")"),
]

# Create notebook structure
notebook = {
    "cells": [],
    "metadata": {},
    "nbformat": 4,
    "nbformat_minor": 4
}

# Add title cell
notebook["cells"].append({
    "cell_type": "markdown",
    "metadata": {},
    "source": [
        "# OpenSky Flight Tracking & CMAPSS Assignment Visualization\\n",
        "\\n",
        "This notebook visualizes:\\n",
        "1. Real-time flight data from OpenSky Network\\n",
        "2. Grounded aircraft detection\\n",
        "3. Aircraft-to-CMAPSS engine mappings\\n",
        "4. Aircraft health data initialization\\n",
        "\\n",
        "**Data Sources:**\\n",
        "- FlightOperations table (DynamoDB)\\n",
        "- AircraftEngineMapping table (DynamoDB)\\n",
        "- AircraftHealth table (DynamoDB)\\n",
        "- AirportMetadata table (DynamoDB)"
    ]
})

# Split code into cells
lines = code.split('\n')
current_cell = []
in_code = False

for line in lines:
    if line.strip().startswith('# ') and len(line.strip()) > 2:
        # New section - save previous cell
        if current_cell:
            notebook["cells"].append({
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": current_cell
            })
            current_cell = []
    
    current_cell.append(line + "\\n")

# Add last cell
if current_cell:
    notebook["cells"].append({
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": current_cell
    })

# Write notebook
with open('01_opensky_flight_tracking.ipynb', 'w') as f:
    json.dump(notebook, f, indent=1)

print("✓ Notebook created: 01_opensky_flight_tracking.ipynb")
