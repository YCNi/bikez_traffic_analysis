
from matplotlib import pyplot as plt

from features import in_standstill

def plot_2D(agents,save_path,lim=None):
    for id in agents.keys():
        plt.scatter(agents[id].x_list, agents[id].y_list, c='b', s=2)
    plt.xlabel('X_2056 (m)')
    plt.ylabel('Y_2056 (m)')
    if lim != None:
        plt.xlim([lim[0], lim[1]])
        plt.ylim([lim[2], lim[3]])
    #plt.title('2D Visualization of agents')
    if save_path is not None:
        plt.savefig(save_path, bbox_inches="tight")
    plt.show()

def plot_2D_bike_lane_color(agents,save_path,lim=None):
    for id in agents.keys():
        colors = []
        for i in range(len(agents[id].in_bike_lane)):
            if agents[id].in_bike_lane[i] == 1:
                colors.append('r')
            elif agents[id].in_bike_lane[i] == 0:
                colors.append('b')
            else:
                colors.append('y')
        plt.scatter(agents[id].x_list, agents[id].y_list, c=colors, s=2)
    plt.xlabel('X_2056 (m)')
    plt.ylabel('Y_2056 (m)')
    if lim != None:
        plt.xlim([lim[0], lim[1]])
        plt.ylim([lim[2], lim[3]])
    #plt.title('2D Visualization of agents')
    if save_path is not None:
        plt.savefig(save_path, bbox_inches="tight")
    plt.show()

def plot_2D_movement(agents,movement,save_path,lim=None):
    for id in agents.keys():
        if agents[id].movement == movement:
            colors = []
            for i in range(len(agents[id].in_bike_lane)):
                if agents[id].in_bike_lane[i] == 1:
                    colors.append('r')
                elif agents[id].in_bike_lane[i] == 0:
                    colors.append('b')
                else:
                    colors.append('y')
            plt.scatter(agents[id].x_list, agents[id].y_list, c=colors)
    plt.xlabel('X_2056 (m)')
    plt.ylabel('Y_2056 (m)')
    if lim != None:
        plt.xlim([lim[0], lim[1]])
        plt.ylim([lim[2], lim[3]])
    #plt.title('2D Visualization of agents of a movement')
    if save_path is not None:
        plt.savefig(save_path, bbox_inches="tight")
    plt.show()

def plot_2D_segment(agents,segment,save_path,lim=None):
    agents_in_segment = {}
    for id in agents.keys():
        for i in range(len(agents[id].segment)):
            if agents[id].segment[i] == segment:
                if (id in agents_in_segment.keys()) == False:
                    agents_in_segment[id] = {'x_list': [], 'y_list': [], 'in_bike_lane': []}
                agents_in_segment[id]['x_list'].append(agents[id].x_list[i])
                agents_in_segment[id]['y_list'].append(agents[id].y_list[i])
                agents_in_segment[id]['in_bike_lane'].append(agents[id].in_bike_lane[i])
    for id in agents_in_segment.keys():
        colors = []
        for i in range(len(agents_in_segment[id]['in_bike_lane'])):
            if agents_in_segment[id]['in_bike_lane'][i] == 1:
                colors.append('r')
            elif agents_in_segment[id]['in_bike_lane'][i] == 0:
                colors.append('b')
            else:
                colors.append('y')
        plt.scatter(agents_in_segment[id]['x_list'], agents_in_segment[id]['y_list'], c=colors)
    plt.xlabel('X_2056 (m)')
    plt.ylabel('Y_2056 (m)')
    if lim != None:
        plt.xlim([lim[0], lim[1]])
        plt.ylim([lim[2], lim[3]])
    #plt.title('2D Visualization of agents on a segment')
    if save_path is not None:
        plt.savefig(save_path, bbox_inches="tight")
    plt.show()

def plot_2D_segment_bike_lane_color(agents,segment,save_path,lim=None):
    agents_in_segment = {}
    for id in agents.keys():
        for i in range(len(agents[id].segment)):
            if agents[id].segment[i] == segment and agents[id].in_bike_lane[i] != 0:
                if (id in agents_in_segment.keys()) == False:
                    agents_in_segment[id] = {'x_list': [], 'y_list': [], 'in_bike_lane': []}
                agents_in_segment[id]['x_list'].append(agents[id].x_list[i])
                agents_in_segment[id]['y_list'].append(agents[id].y_list[i])
                agents_in_segment[id]['in_bike_lane'].append(agents[id].in_bike_lane[i])
    for id in agents_in_segment.keys():
        colors = []
        for i in range(len(agents_in_segment[id]['in_bike_lane'])):
            if agents_in_segment[id]['in_bike_lane'][i] == 1:
                colors.append('r')
            elif agents_in_segment[id]['in_bike_lane'][i] == 0:
                colors.append('b')
            else:
                colors.append('y')
        plt.scatter(agents_in_segment[id]['x_list'], agents_in_segment[id]['y_list'], c=colors)
    plt.xlabel('X_2056 (m)')
    plt.ylabel('Y_2056 (m)')
    if lim != None:
        plt.xlim([lim[0], lim[1]])
        plt.ylim([lim[2], lim[3]])
    #plt.title('2D Visualization of agents on a segment only in bike lane')
    if save_path is not None:
        plt.savefig(save_path, bbox_inches="tight")
    plt.show()

def plot_2D_individual(agents,id,save_path,lim=None):
    colors = []
    for i in range(len(agents[id].in_bike_lane)):
        if agents[id].in_bike_lane[i] == 1:
            colors.append('r')
        elif agents[id].in_bike_lane[i] == 0:
            colors.append('b')
        else:
            colors.append('y')
    plt.scatter(agents[id].x_list, agents[id].y_list, c=colors)
    plt.xlabel('X_2056 (m)')
    plt.ylabel('Y_2056 (m)')
    if lim != None:
        plt.xlim([lim[0], lim[1]])
        plt.ylim([lim[2], lim[3]])
    #plt.title('2D Visualization of an individual agent')
    if save_path is not None:
        plt.savefig(save_path, bbox_inches="tight")
    plt.show()

def plot_pos_lon(agents_dict,save_path,lim=None):
    plt.figure(figsize=(16, 10))
    for id in agents_dict.keys():
        plt.scatter(agents_dict[id]['time'], agents_dict[id]['pos_lon'], c='b', s=2)
    plt.xlabel('Time (s)')
    plt.ylabel('Longitudinal position (m)')
    if lim != None:
        plt.xlim([lim[0], lim[1]])
        plt.ylim([lim[2], lim[3]])
    #plt.title('Position along the segment')
    if save_path is not None:
        plt.savefig(save_path, bbox_inches="tight")
    plt.show()

def plot_pos_lon_standstill(agents_dict,stop_line,standstill,save_path,lim=None):
    plt.figure(figsize=(16, 10))
    for id in agents_dict.keys():
        for i in range(len(agents_dict[id]['pos_lon'])-1):
            is_standstill_moment = False
            if len(standstill[id]) > 0:
                if in_standstill(agents_dict[id]['time'][i], standstill[id]) == True:
                    is_standstill_moment = True
            segment_color = 'r' if is_standstill_moment else 'b'
            plt.plot(agents_dict[id]['time'][i:i+2], agents_dict[id]['smooth_pos_lon'][i:i+2], c=segment_color, linewidth=2)
        #plt.annotate(id, (agents_dict[id]['time'][0], agents_dict[id]['pos_lon'][0]), textcoords="offset points", xytext=(0,10), ha='center', fontsize=8)
    plt.axhline(y=stop_line, color='g', linestyle='-', linewidth=4)
    plt.xlabel('Time (s)', fontsize = 30)
    plt.ylabel('Longitudinal position (m)', fontsize = 30)
    plt.xticks(fontsize=20)
    plt.yticks(fontsize=20)
    if lim != None:
        plt.xlim([lim[0], lim[1]])
        plt.ylim([lim[2], lim[3]])
    #plt.title('Position along the segment with cycles')
    if save_path is not None:
        plt.savefig(save_path, bbox_inches="tight")
    plt.show()

def plot_pos_lon_individual(agents_dict, id, stop_line,standstill,save_path,lim=None):
    plt.figure(figsize=(16, 10))
    colors = []
    for i in range(len(agents_dict[id]['pos_lon'])):
        if len(standstill[id]) > 0:
            if in_standstill(agents_dict[id]['time'][i],standstill[id]) == True:
                colors.append('r')
            else:
                colors.append('b')
        else:
            colors.append('b')
    plt.scatter(agents_dict[id]['time'], agents_dict[id]['pos_lon'], c=colors, s=2)
    plt.annotate(id, (agents_dict[id]['time'][0], agents_dict[id]['pos_lon'][0]), textcoords="offset points", xytext=(0,10), ha='center', fontsize=8)
    plt.axhline(y=stop_line, color='g', linestyle='-', linewidth=2)
    plt.xlabel('Time (s)', fontsize = 30)
    plt.ylabel('Longitudinal position (m)', fontsize = 30)
    plt.xticks(fontsize=20)
    plt.yticks(fontsize=20)
    if lim != None:
        plt.xlim([lim[0], lim[1]])
        plt.ylim([lim[2], lim[3]])
    #plt.title('Position along the segment with cycles')
    if save_path is not None:
        plt.savefig(save_path, bbox_inches="tight")
    plt.show()

def plot_pos_lon_cycles(agents_dict, stop_line,standstill,cycles,save_path,lim=None):
    plt.figure(figsize=(16, 10))
    for id in agents_dict.keys():
        for i in range(len(agents_dict[id]['pos_lon'])-1):
            is_standstill_moment = False
            if len(standstill[id]) > 0:
                if in_standstill(agents_dict[id]['time'][i], standstill[id]) == True:
                    is_standstill_moment = True
            segment_color = 'r' if is_standstill_moment else 'b'
            plt.plot(agents_dict[id]['time'][i:i+2], agents_dict[id]['smooth_pos_lon'][i:i+2], c=segment_color, linewidth=2)
        #plt.annotate(id, (agents_dict[id]['time'][0], agents_dict[id]['pos_lon'][0]), textcoords="offset points", xytext=(0,10), ha='center', fontsize=8)
    plt.axhline(y=stop_line, color='g', linestyle='-', linewidth=4)
    for i in range(len(cycles)):
        plt.axvline(x=cycles[i], color='k', linestyle='--', linewidth=4)
    plt.xlabel('Time (s)', fontsize = 30)
    plt.ylabel('Longitudinal position (m)', fontsize = 30)
    plt.xticks(fontsize=20)
    plt.yticks(fontsize=20)
    if lim != None:
        plt.xlim([lim[0], lim[1]])
        plt.ylim([lim[2], lim[3]])
    #plt.title('Position along the segment with cycles and standstill periods')
    if save_path is not None:
        plt.savefig(save_path, bbox_inches="tight")
    plt.show()

def plot_pos_lon_acc_dec(agents_dict,stop_line,standstill,accel,decel,save_path,lim=None):
    plt.figure(figsize=(16, 10))
    for id in agents_dict.keys():
        colors = ['b' for i in range(len(agents_dict[id]['pos_lon']))]
        if (id in decel) == True:
            if decel[id] is not None:
                decel_start = list(decel[id].keys())[0]
                decel_end = list(decel[id].keys())[-1]
        if (id in accel) == True:
            if accel[id] is not None:
                accel_start = list(accel[id].keys())[0]
                accel_end = list(accel[id].keys())[-1]
        for i in range(len(agents_dict[id]['pos_lon'])):
            if (id in decel) == True:
                if decel[id] is not None:
                    if agents_dict[id]['time'][i] >= decel_start and agents_dict[id]['time'][i] <= decel_end:
                        colors[i] = 'y'
            if len(standstill[id]) > 0:
                if in_standstill(agents_dict[id]['time'][i],standstill[id]) == True:
                    colors[i] = 'r'
            if (id in accel) == True:
                if accel[id] is not None:
                    if agents_dict[id]['time'][i] >= accel_start and agents_dict[id]['time'][i] <= accel_end:
                        colors[i] = 'g'
        plt.scatter(agents_dict[id]['time'], agents_dict[id]['pos_lon'], c=colors, s=5)
        plt.annotate(id, (agents_dict[id]['time'][0], agents_dict[id]['pos_lon'][0]), textcoords="offset points", xytext=(0,10), ha='center', fontsize=8)
    plt.axhline(y=stop_line, color='k', linestyle='-', linewidth=2)
    #for i in range(len(cycles)):
        #plt.axvline(x=cycles[i], color='r', linestyle='--')
    plt.xlabel('Time (s)',fontsize=30)
    plt.ylabel('Longitudinal position (m)',fontsize=30)
    plt.xticks(fontsize=20)
    plt.yticks(fontsize=20)
    if lim != None:
        plt.xlim([lim[0], lim[1]])
        plt.ylim([lim[2], lim[3]])
    #plt.title('Position along the segment with standstill, acceleration, and deceleration periods')
    if save_path is not None:
        plt.savefig(save_path, bbox_inches="tight")
    plt.show()

def plot_lon_pos_overtaking(agents_dict,overtakes,save_path,lim=None):
    plt.figure(figsize=(16, 10))
    for id in agents_dict.keys():
        for i in range(len(agents_dict[id]['pos_lon'])-1):
            is_overtaking = False
            if (id in overtakes) == True:
                for j in range(len(overtakes[id])):
                    start_index = overtakes[id][j][1]
                    end_index = overtakes[id][j][2]
                    if i >= start_index and i <= end_index:
                        is_overtaking = True
                        break
            segment_color = 'r' if is_overtaking else 'b'
            plt.plot(agents_dict[id]['time'][i:i+2], agents_dict[id]['smooth_pos_lon'][i:i+2], c=segment_color, linewidth=4)
        plt.annotate(id, (agents_dict[id]['time'][0], agents_dict[id]['pos_lon'][0]), textcoords="offset points", xytext=(0,10), ha='center', fontsize=14)
    plt.xlabel('Time (s)',fontsize=30)
    plt.ylabel('Longitudinal position (m)',fontsize=30)
    plt.xticks(fontsize=20)
    plt.yticks(fontsize=20)
    if lim != None:
        plt.xlim([lim[0], lim[1]])
        plt.ylim([lim[2], lim[3]])
    #plt.title('Position along the segment with overtakings marked')
    if save_path is not None:
        plt.savefig(save_path, bbox_inches="tight")
    plt.show()

def plot_overtake_behavior(agents_dict,id,overtake_behavior,save_path,lim=None):
    plt.figure(figsize=(16, 10))
    for overtaken in overtake_behavior[3]:
        plt.plot(agents_dict[overtaken]['smooth_pos_lon'],agents_dict[overtaken]['smooth_pos_lat'],c='b',linewidth=5,label='overtaken')
        plt.annotate(overtaken,(agents_dict[overtaken]['smooth_pos_lon'][0],agents_dict[overtaken]['smooth_pos_lat'][0]), fontsize=14)
    plt.plot(agents_dict[id]['smooth_pos_lon'],agents_dict[id]['smooth_pos_lat'],c='r',linewidth=5,label='overtaker')
    plt.annotate(id,(agents_dict[id]['smooth_pos_lon'][0],agents_dict[id]['smooth_pos_lat'][0]), fontsize=14)
    start_index = overtake_behavior[1]
    end_index = overtake_behavior[2]
    start_pos_lon = agents_dict[id]['smooth_pos_lon'][start_index]
    end_pos_lon = agents_dict[id]['smooth_pos_lon'][end_index]
    plt.axvline(x=start_pos_lon,c='y',linestyle='--',linewidth=3)
    plt.axvline(x=end_pos_lon,c='y',linestyle='--',linewidth=3)
    plt.xlabel('longitudinal position (m)',fontsize=30)
    plt.ylabel('lateral position (m)',fontsize=30)
    plt.xticks(fontsize=20)
    plt.yticks(fontsize=20)
    if lim != None:
        plt.xlim([lim[0], lim[1]])
        plt.ylim([lim[2], lim[3]])
    plt.legend(fontsize=30)
    #plt.title('Lane-based positions of overtaker and overtaken(s)')
    if save_path is not None:
        plt.savefig(save_path, bbox_inches="tight")
    plt.show()
