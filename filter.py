
def filter_in_segment(agents,segment,is_forward):
    agents_target = {}
    for id in agents.keys():
        for i in range(len(agents[id].segment)):
            if agents[id].segment[i] == segment:
                if (id in agents_target.keys()) == False:
                    agents_target[id] = {'index':[], 'time':[], 'pos_lon': [], 'pos_lat': [], 'speed_lon': [], 'speed_lat': [], 'acc_lon': [], 'in_bike_lane':[], 'car_lane':[]}
                agents_target[id]['index'].append(i)
                agents_target[id]['time'].append(agents[id].time[i])
                if is_forward == True:
                    agents_target[id]['pos_lon'].append(agents[id].pos_lon[i])
                    agents_target[id]['pos_lat'].append(agents[id].pos_lat[i])
                else:
                    agents_target[id]['pos_lon'].append(-1 * agents[id].pos_lon[i])
                    agents_target[id]['pos_lat'].append(-1 * agents[id].pos_lat[i])
                agents_target[id]['speed_lon'].append(agents[id].speed_lon[i])
                agents_target[id]['speed_lat'].append(agents[id].speed_lat[i])
                agents_target[id]['acc_lon'].append(agents[id].acc_lon[i])
                agents_target[id]['in_bike_lane'].append(agents[id].in_bike_lane[i])
                if len(agents[id].car_lane) > 0:
                    agents_target[id]['car_lane'].append(agents[id].car_lane[i])
    return agents_target

def filter_in_bike_lane(agents_dict):
    agents_target = {}
    for id in agents_dict.keys():
        for i in range(len(agents_dict[id]['in_bike_lane'])):
            if agents_dict[id]['in_bike_lane'][i] != 0:
                if (id in agents_target.keys()) == False:
                    agents_target[id] = {'index':[], 'time':[], 'pos_lon': [], 'pos_lat': [], 'speed_lon': [], 'speed_lat': [], 'smooth_pos_lon': [], 'smooth_pos_lat': [], 'smooth_speed_lon': [], 'smooth_speed_lat': [], 'smooth_acc_lon': [], 'acc_lon':[]}
                agents_target[id]['index'].append(i)
                agents_target[id]['time'].append(agents_dict[id]['time'][i])
                agents_target[id]['pos_lon'].append(agents_dict[id]['pos_lon'][i])
                agents_target[id]['pos_lat'].append(agents_dict[id]['pos_lat'][i])
                agents_target[id]['speed_lon'].append(agents_dict[id]['speed_lon'][i])
                agents_target[id]['speed_lat'].append(agents_dict[id]['speed_lat'][i])
                agents_target[id]['smooth_pos_lon'].append(agents_dict[id]['smooth_pos_lon'][i])
                agents_target[id]['smooth_pos_lat'].append(agents_dict[id]['smooth_pos_lat'][i])
                agents_target[id]['smooth_speed_lon'].append(agents_dict[id]['smooth_speed_lon'][i])
                agents_target[id]['smooth_speed_lat'].append(agents_dict[id]['smooth_speed_lat'][i])
                agents_target[id]['smooth_acc_lon'].append(agents_dict[id]['smooth_acc_lon'][i])
                agents_target[id]['acc_lon'].append(agents_dict[id]['acc_lon'][i])
    return agents_target

def filter_car_lane(agents_dict,lane_id):
    agents_target = {}
    for id in agents_dict.keys():
        for i in range(len(agents_dict[id]['car_lane'])):
            if agents_dict[id]['car_lane'][i] == lane_id:
                if (id in agents_target.keys()) == False:
                    agents_target[id] = {'index':[], 'time':[], 'pos_lon': [], 'pos_lat': [], 'speed_lon': [], 'speed_lat': [], 'smooth_pos_lon': [], 'smooth_pos_lat': [], 'smooth_speed_lon': [], 'smooth_speed_lat': [], 'smooth_acc_lon': [], 'acc_lon':[]}
                agents_target[id]['index'].append(i)
                agents_target[id]['time'].append(agents_dict[id]['time'][i])
                agents_target[id]['pos_lon'].append(agents_dict[id]['pos_lon'][i])
                agents_target[id]['pos_lat'].append(agents_dict[id]['pos_lat'][i])
                agents_target[id]['speed_lon'].append(agents_dict[id]['speed_lon'][i])
                agents_target[id]['speed_lat'].append(agents_dict[id]['speed_lat'][i])
                agents_target[id]['smooth_pos_lon'].append(agents_dict[id]['smooth_pos_lon'][i])
                agents_target[id]['smooth_pos_lat'].append(agents_dict[id]['smooth_pos_lat'][i])
                agents_target[id]['smooth_speed_lon'].append(agents_dict[id]['smooth_speed_lon'][i])
                agents_target[id]['smooth_speed_lat'].append(agents_dict[id]['smooth_speed_lat'][i])
                agents_target[id]['smooth_acc_lon'].append(agents_dict[id]['smooth_acc_lon'][i])
                agents_target[id]['acc_lon'].append(agents_dict[id]['acc_lon'][i])
    return agents_target
