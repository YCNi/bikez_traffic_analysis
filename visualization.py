
from matplotlib import pyplot as plt

def plot_2D(bikes):
    for id in bikes.keys():
        colors = []
        for i in range(len(bikes[id].in_bike_lane)):
            if bikes[id].in_bike_lane[i] == 1:
                colors.append('b')
            elif bikes[id].in_bike_lane[i] == 0:
                colors.append('r')
            else:
                colors.append('y')
        plt.scatter(bikes[id].x_list, bikes[id].y_list, c=colors)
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
                    colors.append('b')
                elif bikes[id].in_bike_lane[i] == 0:
                    colors.append('r')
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
                colors.append('b')
            elif bikes_in_segment[id]['in_bike_lane'][i] == 0:
                colors.append('r')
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
                colors.append('b')
            elif bikes_in_segment[id]['in_bike_lane'][i] == 0:
                colors.append('r')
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
            colors.append('b')
        elif bikes[id].in_bike_lane[i] == 0:
            colors.append('r')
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
                    colors.append('y')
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
                    colors.append('y')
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
