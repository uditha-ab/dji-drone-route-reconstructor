# Drone Route Reconstructor

A vendor-neutral Python pipeline for extracting drone flight telemetry, simplifying noisy trajectories in local metric coordinates via **3D Ramer–Douglas–Peucker (RDP)**, and reconstructing the path in a viewable 3D html file and also in exported as a vendor neutral JSON file.

---

## Overview


This project implements a **"Run manually once-and-Repeat"** mission reconstruction workflow designed for rapid prototyping on commercial DJI platforms:

1. **Capture:** Record a manual reference flight path (using an actual DJI aircraft).
2. **Normalize:** Parse proprietary DJI binary flight logs into a hardware-agnostic intermediate data model.
3. **Simplify:** Project coordinates into a local **East–North–Up (ENU)** metric frame and apply **3D Ramer–Douglas–Peucker** filtering with an explicit lateral error bound ($\epsilon$ in meters) to remove pilot stick jitter.
4. **Reconstruct & Validate:** Export the cleaned waypoints to both a vendor-neutral JSON schema and reconstruct the flight path in 3D html file.

---
## Outputs

Outputs will be provided in the outputs folder. Outputs include the vendor agnostic JSON filght path log and 3D reconstruction of flight path in a html file.

![Interactive plot preview](output/DJIFlightRecord_2021-09-05_[19-23-47]_plot.png)

[View the interactive version](output/DJIFlightRecord_2021-09-05_[19-23-47]_plot.html)


---


## Inputs

Can include DJIFlightLog.txt in this folder but to decript v13 and above DJI flight logs a DJI API key will be needed, and a key is not provided in the files.

---

## Repository Structure

```text
drone-route-reconstructor/
├── README.md
├── requirements.txt
├── .env.example
└── src/
    ├── __init__.py          
    ├── models.py            
    ├── extractor.py         
    ├── simplifier.py        
    ├── wpml_exporter.py     
    ├── visualizer.py        
    └── main.py              
```

---
