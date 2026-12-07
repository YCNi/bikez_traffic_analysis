# BikeZ-ETH traffic flow property analysis
Traffic Engineering Group, Institute for Transport Planning and Systems, ETH Zurich

More about [BikeZ-ETH research project](https://bikez.ethz.ch/)

## Introduction
<img width="2933" height="1650" alt="analysis_framework" src="https://github.com/user-attachments/assets/5a680ab5-56ad-4505-9057-709206680945" />

This repository contains the code to analyze traffic flow properties, including following headways, reaction times, maximum speeds, discharge headways, queue spacings, lateral speeds, and lateral accelerations, from the processed trajectories in the BikeZ-ETH dataset.

The data processing pipeline is not part of this repository and can be found [here](https://github.com/shaimaa-elbaklish/bikeZ_processing.git). 

## config.py
Specify the location, vehicle type, dates, time slots, segment, bound, lane to be analysed here.
The file directory where the data are stored also needs to be customized.

One may also check the registry information, such as the stop line position and bike lane details, here.

A `statistics_summary.json` file is created to store the important output values from the analysis that will be performed.

## prepare_feature.py
The data are first filtered based on the segment and lane selected here. Non-moving (parked) agents and those moving in the reverse direction are excluded.
An additional data smoothing is performed.
Standstill phases are detected for every agent.
If the segment is an approaching segment toward a signalized intersection, the departure cycles would be found.

The input parameters include the time threshold and fluctuation threshold for detecting a standstill phase. A distance threshold also needs to be specified to combine closely-spaced standstill phases.
A passing interval threshold determines when the passing event is in a new departure cycle.
The output pickle files will be used by the subsequent analysis.

## headway.py
Regardless of the segment role, the following headway analysis can be applied to all lanes.

A look ahead distance threshold needs to be specify to limit the headways included in the analysis.
By reading in the filtered trajectory data on the target lane and the standstill phases, the headway at every time instance is then computed.
The distribution is analysed by fitting a log-normal distribution.

This needs to be performed before the analysis of maximum speeds.

## lateral_dynamics.py
This lateral dynamics during overtaking manoeuvres are analysed by first finding all the overtaking events.
The start of overtaking is identified based on a lateral movement distance threshold, which can be modified in `overtaking.py`.

For every event, the lateral acceleration is analysed by fitting a constant acceleration movement profile.
The maximum lateral speed reached is also analysed.

## max_speed.py
Using the following headway information, the maximum speeds of all agents on the target lane are then found.
The distribution is fitted with a normal distribution.

## approach_attributes.py
With the standstill phases and departure cycles identified in `prepare_feature.py`, the queues are found.
A queue stores the vehicle IDs and their longitudinal positions.
This enables the analysis of jam spacings and saturated (discharge) headways.

The maximum longitudinal deceleration and acceleration can also be analysed after getting the profiles before and after the standstill phase for every agent.
Note that a speed difference threshold needs to be specified to find the end of the acceleration phase.

## To cite
Coming soon
