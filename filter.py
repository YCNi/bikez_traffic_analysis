
def filter_in_segment(bikes,segment):
    bikes_target = {}
    for id in bikes.keys():
        for i in range(len(bikes[id].segment)):
            if bikes[id].segment[i] == segment:
                if (id in bikes_target.keys()) == False:
                    bikes_target[id] = {'index':[], 'time':[], 'pos_lon': [], 'in_bike_lane':[]}
                bikes_target[id]['index'].append(i)
                bikes_target[id]['time'].append(bikes[id].time[i])
                bikes_target[id]['pos_lon'].append(bikes[id].pos_lon[i])
                bikes_target[id]['in_bike_lane'].append(bikes[id].in_bike_lane[i])
    return bikes_target

def filter_in_bike_lane(bikes_dict):
    bikes_target = {}
    for id in bikes_dict.keys():
        for i in range(len(bikes_dict[id]['in_bike_lane'])):
            if bikes_dict[id]['in_bike_lane'][i] != 0:
                if (id in bikes_target.keys()) == False:
                    bikes_target[id] = {'index':[], 'time':[], 'pos_lon': []}
                bikes_target[id]['index'].append(i)
                bikes_target[id]['time'].append(bikes_dict[id]['time'][i])
                bikes_target[id]['pos_lon'].append(bikes_dict[id]['pos_lon'][i])
    return bikes_target
