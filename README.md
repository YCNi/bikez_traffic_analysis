# BikeZ-ETH traffic flow property analysis
Traffic Engineering Group, Institute for Transport Planning and Systems, ETH Zurich

More about [BikeZ-ETH research project](https://bikez.ethz.ch/)

## Introduction
<img width="2933" height="1650" alt="analysis_framework" src="https://github.com/user-attachments/assets/5a680ab5-56ad-4505-9057-709206680945" />

This repository contains the code to analyze traffic flow properties, including following headways, reaction times, maximum speeds, discharge headways, queue spacings, lateral speeds, and lateral accelerations, from the processed trajectories in the BikeZ-ETH dataset.

The data processing pipeline is not part of this repository and can be found [here](https://github.com/shaimaa-elbaklish/bikeZ_processing.git). 

Different from pure statistical approaches proposed in the past, this framework aims to utilize the full potential of trajectories by first identifying behavioural features, such as standstill and overtaking, with rule-based logic before analysing the properties.

## Workflow
1. Set the location, vehicle type, dates, time slots, segment, bound, lane and data directory in `config.py`.
2. Run `prepare_feature.py` to filter, smooth and detect standstill phases (and departure cycles for approach segments).
3. Run the analyses that fit your segment.

## config.py
Specify the location, vehicle type, dates, time slots, segment, bound, lane to be analysed here.
The file directory where the data are stored also needs to be customized.

One may also check the registry information, such as the stop line position and bike lane details, here.

A `statistics_summary.json` file is created to store the important output values from the analysis that will be performed.

## prepare_feature.py
The data are first filtered based on the segment and lane selected here. Non-moving (parked) agents and those moving in the reverse direction are excluded.
An additional data smoothing is performed.
Standstill phases are detected for every agent.
If the segment is an approach segment toward a signalized intersection, the departure cycles would be found.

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
For all departure segments, the lateral dynamics during overtaking manoeuvres are analysed by first finding all the overtaking events from all the trajectory crossings.
The start of overtaking is identified based on a lateral movement distance threshold, which can be modified in `overtaking.py`.

For every event, the lateral acceleration is analysed by fitting a constant acceleration movement profile.
The maximum lateral speed reached is also analysed.

## max_speed.py
For all departure segments, the maximum speeds of all agents on the target lane are then found.
If the following headway is smaller than a pre-defined threshold, the speed value is excluded as the agent is considered to be traveling in the following condition in that time instance.
The distribution is then fitted with a normal distribution.

## approach_attributes.py
With the standstill phases and departure cycles identified in `prepare_feature.py`, the queues are found for all approach segment.
A queue stores the vehicle IDs and their longitudinal positions.
This enables the analysis of jam spacings and saturated (discharge) headways.

The maximum longitudinal deceleration and acceleration can also be analysed after getting the profiles before and after the standstill phase for every agent.
Note that a speed difference threshold needs to be specified to find the end of the acceleration phase.

## response_time.py
For all lanes regardless of the segment role, the response time of followers to their leaders can be estimated. Continuous leader-follower episodes are extracted using a look ahead distance threshold; short episodes and episodes with no movement are discarded. For every episode, the follower's acceleration is cross-correlated with the delayed relative speed (Pearson, Spearman or Kendall), and the response time is the delay that maximizes the score.
The log-normal fit of the distribution is saved with the mean and standard deviation to `statistics_summary.json`.

## bfd.py
Derives the fundamental diagram of the target lane from leader-follower episodes (BFD = bike fundamental diagram; a similar pipeline applies to car with PFD = platoon fundamental diagram). For every pair of consecutive frames, a pseudo-state (density, flow, speed) is computed from the space-time region spanned by the follower and its leader. The pseudo-states are then aggregated into density bins. Optionally, a fundamental diagram is calibrated to the binned data with differential evolution: the Wu model for bikes (with an optional capacity drop) and the exponential model for vehicles.

## To cite
Coming soon
