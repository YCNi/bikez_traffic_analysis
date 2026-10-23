import pandas as pd
import pickle
from statistics import mean
from matplotlib import pyplot as plt
import numpy as np

from read_data import read_data
from filter import filter_in_bike_lane, filter_in_segment, filter_car_lane
from visualization import plot_2D, plot_2D_raw, plot_2D_movement, plot_2D_segment, plot_2D_segment_in_bike_lane, plot_2D_individual, plot_pos_lon, plot_pos_lon_cycles, plot_pos_lon_individual, plot_pos_lon_standstill, plot_pos_lon_acc_dec, plot_lon_pos_overtaking, plot_overtake_behavior
from detection_functions import detect_standstill, find_cycles, find_passhw_thres, find_reverse_parking, manual_clean_cycles
from features import smooth_pos_speed
from config import location, v_type, dates, time_slots, segment_bound, segment_role, file_directory, intersection_type, geometry_store, segment_registry, movement_registry, is_forward, lane_id, lane_width, output_directory

agg_period = 30
det_pos = 175
low_flow = 10 * 120

Some speed drop larger than max speed
How to make sure the speed drop is due to crossing

def find_crossing_events(agents_segment_dict):
    forward_agents = {}
    backward_agents = {}
    
    # Step 1: Classify agents into forward and backward based on net displacement
    for aid, data in agents_segment_dict.items():
        times = np.array(data['time'])
        lons = np.array(data['pos_lon'])
        
        if len(times) < 2:
            continue
        
        if lons[-1] > lons[0]:
            forward_agents[aid] = (times, lons)
        else:
            backward_agents[aid] = (times, lons)

    crossing_events = {}

    # Step 2: Compare each forward agent with each backward agent
    for f_id, (f_time, f_lon) in forward_agents.items():
        # Fast lookup mapping for time -> position
        f_time_to_lon = dict(zip(f_time, f_lon))

        crossing_events[f_id] = {}
        
        for b_id, (b_time, b_lon) in backward_agents.items():
            b_time_to_lon = dict(zip(b_time, b_lon))
            
            # Find exact overlapping timestamps where both bikes exist
            common_times = np.intersect1d(f_time, b_time)
            
            if len(common_times) < 2:
                continue
                
            # Extract positions at the shared timestamps
            pos_f = np.array([f_time_to_lon[t] for t in common_times])
            pos_b = np.array([b_time_to_lon[t] for t in common_times])
            
            # Compute position difference: pos_forward - pos_backward
            diff = pos_f - pos_b
            
            # Step 3: Detect sign changes and grab the timestamp right after
            sign_changes = np.where(np.diff(np.signbit(diff)))[0]
            
            for idx in sign_changes:
                # common_times[idx + 1] is the exact timestamp right *after* they cross
                t_after = common_times[idx + 1]
                pos_after = pos_f[idx + 1]
                if pos_after > 140 and pos_after < 200:
                    crossing_events[f_id][b_id] = (float(t_after), pos_after)

    return crossing_events

def calculate_crossing_speeds(agents_segment_dict, crossing_events):

    crossing_dec_speeds = {}

    for f_id, backward_dict in crossing_events.items():
        if f_id not in agents_segment_dict or not backward_dict:
            continue

        f_times = np.array(agents_segment_dict[f_id]['time'])
        f_speeds = np.array(agents_segment_dict[f_id]['smooth_speed_lon'])
        
        if len(f_times) == 0 or len(f_speeds) == 0:
            continue
        
        crossing_dec_speeds[f_id] = {}
        
        for b_id, event_data in backward_dict.items():
            # Unpack the crossing event tuple (time, pos)
            c_time, c_pos = event_data

            mask = f_times <= c_time
            if not np.any(mask):
                continue
                
            valid_speeds = f_speeds[mask]
            # Remove any potential NaNs just in case
            valid_speeds = valid_speeds[np.isfinite(valid_speeds)]
            
            if len(valid_speeds) == 0:
                continue
                
            max_speed = float(np.max(valid_speeds))
            min_speed = float(np.min(valid_speeds))
            speed_drop = max_speed - min_speed
            
            crossing_dec_speeds[f_id][b_id] = (max_speed, speed_drop)
    
    return crossing_dec_speeds

def passing_det_pos(time_list, pos_list, speed_list, det_pos):
    dir = None
    t = None
    v = None
    for i in range(len(time_list)-1):
        if pos_list[i] <= det_pos and pos_list[i+1] >= det_pos:
            dir = 'forward'
            t = time_list[i+1]
            v = speed_list[i+1]
        elif pos_list[i] >= det_pos and pos_list[i+1] <= det_pos:
            dir = 'backward'
            t = time_list[i+1]
            v = speed_list[i+1]
    return dir, t, v

def plot_pos_lon_crossings(agents_dict,crossing_events,range_tuple=None):
    plt.figure(figsize=(16, 10))
    for id in agents_dict.keys():
        plt.scatter(agents_dict[id]['time'], agents_dict[id]['pos_lon'], c='b', s=2)
    for f_id in crossing_events:
        for b_id in crossing_events[f_id]:
            plt.scatter(crossing_events[f_id][b_id][0],crossing_events[f_id][b_id][1], c='r', s=5)
    plt.xlabel('Time (s)')
    plt.ylabel('Longitudinal position (m)')
    if range_tuple != None:
        plt.xlim([range_tuple[0], range_tuple[1]])
        plt.ylim([range_tuple[2], range_tuple[3]])
    #plt.title('Position along the segment')
    plt.show()

def analyse_bidirectional_flow():

    print('Location:',location)
    print('Vehicle type:',v_type)
    print('Segment:',segment_bound)
    print('lane width',lane_width,'m')

    passings = {}

    flow_forward = []
    flow_backward = []
    avg_speed = []
    speed_drops = []

    for d in dates:

        print(d)

        for ts in time_slots:

            print(ts)

            date = d
            time_slot = ts

            data_file_name = repr(location) + "_" + v_type + "_" + date + "_" + time_slot + "_lane.csv"
            df = pd.read_csv(file_directory + "location_" + repr(location) + "\\" + data_file_name)

            agents = read_data(df)
            print('In total:',len(agents),'agents')

            min_x = min([min(agents[id].x_list) for id in agents])
            max_x = max([max(agents[id].x_list) for id in agents])
            min_y = min([min(agents[id].y_list) for id in agents])
            max_y = max([max(agents[id].y_list) for id in agents])

            agents_segment_dict = filter_in_segment(agents,segment_bound,is_forward)
            #plot_2D_segment_in_bike_lane(agents,segment_bound,(min_x,max_x,min_y,max_y))

            agents_segment_dict = smooth_pos_speed(agents_segment_dict, window_size=10)

            if lane_id == 'b':
                agents_lane_dict = filter_in_bike_lane(agents_segment_dict)
            else:
                agents_lane_dict = filter_car_lane(agents_segment_dict,lane_id=lane_id)
            with open(output_directory + "agents_lane_dict_" + repr(location) + "_" + v_type + "_" + date + "_" + time_slot + ".pkl", "wb") as f:
                pickle.dump(agents_lane_dict, f)

            #plot_pos_lon(agents_lane_dict)

            # get crossing times and store into a list of tuple
            crossing_events = find_crossing_events(agents_lane_dict)

            plot_pos_lon_crossings(agents_lane_dict,crossing_events)

            # get speed drops for every crossing
            crossing_dec_speeds = calculate_crossing_speeds(agents_lane_dict, crossing_events)

            for f_id in crossing_dec_speeds:
                for b_id in crossing_dec_speeds[f_id]:
                    (max_speed, speed_drop) = crossing_dec_speeds[f_id][b_id]
                    speed_drops.append((max_speed, speed_drop))

            # collect crossing det pos time
            for id in agents_lane_dict:
                dir, pass_time, pass_speed = passing_det_pos(agents_lane_dict[id]['time'], agents_lane_dict[id]['pos_lon'], agents_lane_dict[id]['smooth_speed_lon'], det_pos)
                if dir is not None:
                    passings[pass_time] = (dir,pass_speed)

            # loop through every window and add count
            max_t = max([max(agents_lane_dict[id]['time']) for id in agents_lane_dict])
            print(max_t)
            t = 0
            while t + agg_period <= max_t:
                count_forward = 0
                count_backward = 0
                speeds = []
                for pass_time in passings.keys():
                    if pass_time > t and pass_time <= t + agg_period:
                        if passings[pass_time][0] == 'forward':
                            count_forward += 1
                        elif passings[pass_time][0] == 'backward':
                            count_backward += 1
                        speeds.append(passings[pass_time][1])
                        continue
                if len(speeds) > 0:
                    flow_forward.append(count_forward*120)
                    flow_backward.append(count_backward*120)
                    avg_speed.append(mean(speeds))
                t += agg_period
    
    return speed_drops, flow_forward, flow_backward, avg_speed

def plot_speed_drops(speed_drops):
    plt.figure(figsize=(6, 4))
    plt.scatter([speed_drops[i][0] for i in range(len(speed_drops))], [speed_drops[i][1] for i in range(len(speed_drops))], color='black')
    plt.xlabel("Maximum speed (m/s)")
    plt.ylabel("Speed drop (m/s)")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    #plt.savefig(output_directory + "bidirectional_speed_drops.pdf")
    plt.show()

def exclude_low_flow(flow_forward, flow_backward, avg_speed):
    filtered_flow_forward = []
    filtered_flow_backward = []
    filtered_avg_speed = []
    for i in range(len(flow_forward)):
        if flow_forward[i] > low_flow:
            filtered_flow_forward.append(flow_forward[i])
            filtered_flow_backward.append(flow_backward[i])
            filtered_avg_speed.append(avg_speed[i])
    return filtered_flow_forward, filtered_flow_backward, filtered_avg_speed

def plot_ratio_counterflow(filtered_flow_forward,filtered_flow_backward,filtered_avg_speed):
    flow_sum = [filtered_flow_forward[i] + filtered_flow_backward[i] for i in range(len(filtered_flow_forward))]
    forward_ratio = [filtered_flow_forward[i] / flow_sum[i] for i in range(len(filtered_flow_forward))]

    bin_size = 0.05
    min_ratio = (min(forward_ratio) // bin_size) * bin_size
    max_ratio = (max(forward_ratio) // bin_size) * bin_size
    print(min_ratio,max_ratio)
    bins = np.arange(min_ratio, max_ratio + bin_size, bin_size).tolist()
    x_binned = [x+bin_size/2 for x in bins]
    print(x_binned)
    y_binned = []
    for x in bins:
        ys = []
        for i in range(len(forward_ratio)):
            ratio = forward_ratio[i]
            if ratio >= x and ratio < (x + bin_size):
                ys.append(filtered_avg_speed[i])
        if len(ys) > 0:
            y_binned.append(mean(ys))
        else:
            x_binned.remove(x+bin_size/2)
    print(y_binned)
    plt.figure(figsize=(6, 4))
    plt.scatter(forward_ratio, filtered_avg_speed, color='black')
    plt.plot(x_binned,y_binned,color='red',marker='o')
    plt.xlabel("Ratio of EB flow")
    plt.ylabel("Mean speed (m/s)")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_directory + "bidirectional_flow_speed.pdf")
    plt.show()

if __name__ == "__main__":
    print("Analysing bidirectional flow...")
    speed_drops, flow_forward, flow_backward, avg_speed = analyse_bidirectional_flow()
    plot_speed_drops(speed_drops)
    #filtered_flow_forward, filtered_flow_backward, filtered_avg_speed = exclude_low_flow(flow_forward, flow_backward, avg_speed)
    #plot_ratio_counterflow(filtered_flow_forward, filtered_flow_backward, filtered_avg_speed)

# careful analysis of speed and flow with Edie's definition
