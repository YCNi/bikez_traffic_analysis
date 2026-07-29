
def filter_in_segment(bikes,segment,invert):
    bikes_target = {}
    for id in bikes.keys():
        for i in range(len(bikes[id].segment)):
            if bikes[id].segment[i] == segment:
                if (id in bikes_target.keys()) == False:
                    bikes_target[id] = {'index':[], 'time':[], 'pos_lon': [], 'pos_lat': [], 'speed_lon': [], 'speed_lat': [], 'acc_lon': [], 'in_bike_lane':[]}
                bikes_target[id]['index'].append(i)
                bikes_target[id]['time'].append(bikes[id].time[i])
                if invert == False:
                    bikes_target[id]['pos_lon'].append(bikes[id].pos_lon[i])
                else:
                    bikes_target[id]['pos_lon'].append(-1 * bikes[id].pos_lon[i])
                bikes_target[id]['pos_lat'].append(bikes[id].pos_lat[i])
                bikes_target[id]['speed_lon'].append(bikes[id].speed_lon[i])
                bikes_target[id]['speed_lat'].append(bikes[id].speed_lat[i])
                bikes_target[id]['acc_lon'].append(bikes[id].acc_lon[i])
                bikes_target[id]['in_bike_lane'].append(bikes[id].in_bike_lane[i])
    return bikes_target

def filter_in_bike_lane(bikes_dict):
    bikes_target = {}
    for id in bikes_dict.keys():
        for i in range(len(bikes_dict[id]['in_bike_lane'])):
            if bikes_dict[id]['in_bike_lane'][i] != 0:
                if (id in bikes_target.keys()) == False:
                    bikes_target[id] = {'index':[], 'time':[], 'pos_lon': [], 'pos_lat': [], 'speed_lon': [], 'speed_lat': [], 'smooth_pos_lon': [], 'smooth_pos_lat': [], 'smooth_speed_lon': [], 'smooth_speed_lat': [], 'acc_lon':[]}
                bikes_target[id]['index'].append(i)
                bikes_target[id]['time'].append(bikes_dict[id]['time'][i])
                bikes_target[id]['pos_lon'].append(bikes_dict[id]['pos_lon'][i])
                bikes_target[id]['pos_lat'].append(bikes_dict[id]['pos_lat'][i])
                bikes_target[id]['speed_lon'].append(bikes_dict[id]['speed_lon'][i])
                bikes_target[id]['speed_lat'].append(bikes_dict[id]['speed_lat'][i])
                bikes_target[id]['smooth_pos_lon'].append(bikes_dict[id]['smooth_pos_lon'][i])
                bikes_target[id]['smooth_pos_lat'].append(bikes_dict[id]['smooth_pos_lat'][i])
                bikes_target[id]['smooth_speed_lon'].append(bikes_dict[id]['smooth_speed_lon'][i])
                bikes_target[id]['smooth_speed_lat'].append(bikes_dict[id]['smooth_speed_lat'][i])
                bikes_target[id]['acc_lon'].append(bikes_dict[id]['acc_lon'][i])
    return bikes_target
