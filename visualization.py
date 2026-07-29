
from matplotlib import pyplot as plt

def plot_2D_raw(bikes):
    for id in bikes.keys():
        plt.scatter(bikes[id].x_list, bikes[id].y_list, c='b', s=2)
    plt.xlabel('X_2056 (m)')
    plt.ylabel('Y_2056 (m)')
    #plt.title('2D Visualization of Bikes')
    plt.show()

def plot_2D(bikes):
    for id in bikes.keys():
        colors = []
        for i in range(len(bikes[id].in_bike_lane)):
            if bikes[id].in_bike_lane[i] == 1:
                colors.append('r')
            elif bikes[id].in_bike_lane[i] == 0:
                colors.append('b')
            else:
                colors.append('y')
        plt.scatter(bikes[id].x_list, bikes[id].y_list, c=colors, s=2)
    plt.xlabel('X_2056 (m)')
    plt.ylabel('Y_2056 (m)')
    #plt.title('2D Visualization of Bikes')
    plt.show()

def plot_2D_movement(bikes,movement):
    for id in bikes.keys():
        if bikes[id].movement == movement:
            colors = []
            for i in range(len(bikes[id].in_bike_lane)):
                if bikes[id].in_bike_lane[i] == 1:
                    colors.append('r')
                elif bikes[id].in_bike_lane[i] == 0:
                    colors.append('b')
                else:
                    colors.append('y')
            plt.scatter(bikes[id].x_list, bikes[id].y_list, c=colors)
    plt.xlabel('X_2056 (m)')
    plt.ylabel('Y_2056 (m)')
    #plt.title('2D Visualization of Bikes of a movement')
    plt.show()

def plot_2D_segment(bikes,segment):
    bikes_in_segment = {}
    for id in bikes.keys():
        for i in range(len(bikes[id].segment)):
            if bikes[id].segment[i] == segment:
                if (id in bikes_in_segment.keys()) == False:
                    bikes_in_segment[id] = {'x_list': [], 'y_list': [], 'in_bike_lane': []}
                bikes_in_segment[id]['x_list'].append(bikes[id].x_list[i])
                bikes_in_segment[id]['y_list'].append(bikes[id].y_list[i])
                bikes_in_segment[id]['in_bike_lane'].append(bikes[id].in_bike_lane[i])
    for id in bikes_in_segment.keys():
        colors = []
        for i in range(len(bikes_in_segment[id]['in_bike_lane'])):
            if bikes_in_segment[id]['in_bike_lane'][i] == 1:
                colors.append('r')
            elif bikes_in_segment[id]['in_bike_lane'][i] == 0:
                colors.append('b')
            else:
                colors.append('y')
        plt.scatter(bikes_in_segment[id]['x_list'], bikes_in_segment[id]['y_list'], c=colors)
    plt.xlabel('X_2056 (m)')
    plt.ylabel('Y_2056 (m)')
    #plt.title('2D Visualization of Bikes on a segment')
    plt.show()

def plot_2D_segment_in_bike_lane(bikes,segment):
    bikes_in_segment = {}
    for id in bikes.keys():
        for i in range(len(bikes[id].segment)):
            if bikes[id].segment[i] == segment and bikes[id].in_bike_lane[i] != 0:
                if (id in bikes_in_segment.keys()) == False:
                    bikes_in_segment[id] = {'x_list': [], 'y_list': [], 'in_bike_lane': []}
                bikes_in_segment[id]['x_list'].append(bikes[id].x_list[i])
                bikes_in_segment[id]['y_list'].append(bikes[id].y_list[i])
                bikes_in_segment[id]['in_bike_lane'].append(bikes[id].in_bike_lane[i])
    for id in bikes_in_segment.keys():
        colors = []
        for i in range(len(bikes_in_segment[id]['in_bike_lane'])):
            if bikes_in_segment[id]['in_bike_lane'][i] == 1:
                colors.append('r')
            elif bikes_in_segment[id]['in_bike_lane'][i] == 0:
                colors.append('b')
            else:
                colors.append('y')
        plt.scatter(bikes_in_segment[id]['x_list'], bikes_in_segment[id]['y_list'], c=colors)
    plt.xlabel('X_2056 (m)')
    plt.ylabel('Y_2056 (m)')
    #plt.title('2D Visualization of Bikes on a segment only in bike lane')
    plt.show()

def plot_2D_individual(bikes, id):
    colors = []
    for i in range(len(bikes[id].in_bike_lane)):
        if bikes[id].in_bike_lane[i] == 1:
            colors.append('r')
        elif bikes[id].in_bike_lane[i] == 0:
            colors.append('b')
        else:
            colors.append('y')
    plt.scatter(bikes[id].x_list, bikes[id].y_list, c=colors)
    plt.xlabel('X_2056 (m)')
    plt.ylabel('Y_2056 (m)')
    #plt.title('2D Visualization of an individual bike')
    plt.show()

def plot_pos_lon(bikes_dict):
    plt.figure(figsize=(16, 10))
    for id in bikes_dict.keys():
        plt.scatter(bikes_dict[id]['time'], bikes_dict[id]['pos_lon'], c='b', s=2)
    plt.xlabel('Time (s)')
    plt.ylabel('Longitudinal position (m)')
    #plt.xlim([0, 1400])
    #plt.ylim([50, 220])
    #plt.title('Position along the segment')
    plt.show()

def plot_pos_lon_standstill(bikes_dict, stop_line, standstill):
    plt.figure(figsize=(16, 10))
    for id in bikes_dict.keys():
        colors = []
        for i in range(len(bikes_dict[id]['pos_lon'])):
            if standstill[id] is not None:
                if bikes_dict[id]['time'][i] >= standstill[id][0] and bikes_dict[id]['time'][i] <= standstill[id][1]:
                    colors.append('r')
                else:
                    colors.append('b')
            else:
                colors.append('b')
        plt.scatter(bikes_dict[id]['time'], bikes_dict[id]['pos_lon'], c=colors, s=2)
        plt.annotate(id, (bikes_dict[id]['time'][0], bikes_dict[id]['pos_lon'][0]), textcoords="offset points", xytext=(0,10), ha='center', fontsize=8)
    plt.axhline(y=stop_line, color='g', linestyle='-', linewidth=2)
    plt.xlabel('Time (s)')
    plt.ylabel('Longitudinal position (m)')
    #plt.xlim([0, 1400])
    #plt.ylim([50, 220])
    #plt.title('Position along the segment with cycles')
    plt.show()

def plot_pos_lon_cycles(bikes_dict, stop_line, standstill, cycles):
    plt.figure(figsize=(16, 10))
    for id in bikes_dict.keys():
        colors = []
        for i in range(len(bikes_dict[id]['pos_lon'])):
            if standstill[id] is not None:
                if bikes_dict[id]['time'][i] >= standstill[id][0] and bikes_dict[id]['time'][i] <= standstill[id][1]:
                    colors.append('r')
                else:
                    colors.append('b')
            else:
                colors.append('b')
        plt.scatter(bikes_dict[id]['time'], bikes_dict[id]['pos_lon'], c=colors, s=2)
        plt.annotate(id, (bikes_dict[id]['time'][0], bikes_dict[id]['pos_lon'][0]), textcoords="offset points", xytext=(0,10), ha='center', fontsize=8)
    plt.axhline(y=stop_line, color='g', linestyle='-', linewidth=2)
    for i in range(len(cycles)):
        plt.axvline(x=cycles[i], color='r', linestyle='--')
    plt.xlabel('Time (s)')
    plt.ylabel('Longitudinal position (m)')
    #plt.xlim([0, 1400])
    #plt.ylim([50, 220])
    #plt.title('Position along the segment with cycles and standstill periods')
    plt.show()

def plot_pos_lon_acc_dec(bikes_dict, stop_line, standstill, accel, decel, x_min, x_max, y_min, y_max):
    plt.figure(figsize=(16, 10))
    for id in bikes_dict.keys():
        colors = ['b' for i in range(len(bikes_dict[id]['pos_lon']))]
        if (id in decel) == True:
            if decel[id] is not None:
                decel_start = list(decel[id].keys())[0]
                decel_end = list(decel[id].keys())[-1]
        if (id in accel) == True:
            if accel[id] is not None:
                accel_start = list(accel[id].keys())[0]
                accel_end = list(accel[id].keys())[-1]
        for i in range(len(bikes_dict[id]['pos_lon'])):
            if (id in decel) == True:
                if decel[id] is not None:
                    if bikes_dict[id]['time'][i] >= decel_start and bikes_dict[id]['time'][i] <= decel_end:
                        colors[i] = 'y'
            if standstill[id] is not None:
                if bikes_dict[id]['time'][i] >= standstill[id][0] and bikes_dict[id]['time'][i] <= standstill[id][1]:
                    colors[i] = 'r'
            if (id in accel) == True:
                if accel[id] is not None:
                    if bikes_dict[id]['time'][i] >= accel_start and bikes_dict[id]['time'][i] <= accel_end:
                        colors[i] = 'g'
        plt.scatter(bikes_dict[id]['time'], bikes_dict[id]['pos_lon'], c=colors, s=5)
        plt.annotate(id, (bikes_dict[id]['time'][0], bikes_dict[id]['pos_lon'][0]), textcoords="offset points", xytext=(0,10), ha='center', fontsize=8)
    plt.axhline(y=stop_line, color='k', linestyle='-', linewidth=2)
    #for i in range(len(cycles)):
        #plt.axvline(x=cycles[i], color='r', linestyle='--')
    plt.xlabel('Time (s)',fontsize=25)
    plt.ylabel('Longitudinal position (m)',fontsize=25)
    plt.xlim([x_min, x_max])
    plt.ylim([y_min, y_max])
    #plt.title('Position along the segment with standstill, acceleration, and deceleration periods')
    plt.show()

def plot_lon_pos_overtaking(bikes_dict,overtakes,time_min,time_max,lon_pos_min,lon_pos_max):
    plt.figure(figsize=(16, 10))
    for id in bikes_dict.keys():
        colors = ['b' for i in range(len(bikes_dict[id]['pos_lon']))]
        if (id in overtakes) == True:
            for i in range(len(overtakes[id])):
                start_index = overtakes[id][i][1]
                end_index = overtakes[id][i][2]
                colors[start_index:end_index+1] = ['r' for j in range(start_index,end_index+1)]
        plt.scatter(bikes_dict[id]['time'], bikes_dict[id]['pos_lon'], c=colors, s=2)
        plt.annotate(id, (bikes_dict[id]['time'][0], bikes_dict[id]['pos_lon'][0]), textcoords="offset points", xytext=(0,10), ha='center', fontsize=8)
    plt.xlabel('Time (s)')
    plt.ylabel('Longitudinal position (m)')
    plt.xlim([time_min,time_max])
    plt.ylim([lon_pos_min,lon_pos_max])
    #plt.title('Position along the segment with overtakings marked')
    plt.show()

def plot_overtake_behavior(bikes_dict,id,overtake_behavior):
    plt.figure(figsize=(16, 6))
    for overtaken in overtake_behavior[3]:
        plt.plot(bikes_dict[overtaken]['smooth_pos_lon'],bikes_dict[overtaken]['smooth_pos_lat'],c='b')
        plt.annotate(overtaken,(bikes_dict[overtaken]['smooth_pos_lon'][0],bikes_dict[overtaken]['smooth_pos_lat'][0]))
    plt.plot(bikes_dict[id]['smooth_pos_lon'],bikes_dict[id]['smooth_pos_lat'],c='r')
    plt.annotate(id,(bikes_dict[id]['smooth_pos_lon'][0],bikes_dict[id]['smooth_pos_lat'][0]))
    start_index = overtake_behavior[1]
    end_index = overtake_behavior[2]
    start_pos_lon = bikes_dict[id]['smooth_pos_lon'][start_index]
    end_pos_lon = bikes_dict[id]['smooth_pos_lon'][end_index]
    plt.axvline(x=start_pos_lon,c='y',linestyle='--')
    plt.axvline(x=end_pos_lon,c='y',linestyle='--')
    plt.xlabel('longitudinal position (m)')
    plt.ylabel('lateral position (m)')
    #plt.xlim([0, 1400])
    #plt.ylim([50, 220])
    #plt.title('Lane-based positions of overtaker and overtaken(s)')
    plt.show()
