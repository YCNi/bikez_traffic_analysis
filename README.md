# BikeZ-ETH traffic flow property analysis
Traffic Engineering Group, Institute for Transport Planning and Systems, ETH Zurich

More about [BikeZ-ETH research project](https://bikez.ethz.ch/)

## Introduction
<img width="2933" height="1650" alt="analysis_framework" src="https://github.com/user-attachments/assets/5a680ab5-56ad-4505-9057-709206680945" />

This repository contains the code to analyze traffic flow properties, including fundamental diagrams, following headways, reaction times, maximum speeds, discharge headways, queue spacings, lateral speeds, and lateral accelerations, from the processed trajectories in the BikeZ-ETH dataset.

The data processing pipeline is not part of this repository and can be found [here](https://github.com/shaimaa-elbaklish/bikeZ_processing.git). 

## config.py
Specify the location, vehicle type, dates, time slots, segment, bound, lane to be analysed here.
The file directory where the data are stored also needs to be customized.
One may also check the registry information, such as the stop line position and bike lane details, here.
A `statistics_summary.json` file is created to store the output from the analysis that will be performed.

## prepare_feature.py
The data are first filtered based on the segment and lane selected here. Non-moving (parked) agents and those moving in the reverse direction are excluded.
An additional data smoothing is performed.
Standstill phases are detected for every agent.
If the segment is an approaching segment toward a signalized intersection, the departure cycles would be found.

The input parameters include the time threshold and fluctuation threshold for detecting a standstill phase. A distance threshold also needs to be specified to combine closely-spaced standstill phases. 
The output pickle files will be used by the subsequent analysis.

## To cite
Coming soon
