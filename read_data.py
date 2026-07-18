
from bike_object import bike

def read_data(df):
    bikes = {}
    for i in range(df.shape[0]):
        id = df['veh_id'][i]
        if (id in bikes.keys()) == False:
            bikes[id] = bike(id)
        bikes[id].time.append(round(df['time'][i],1))
        bikes[id].x_list.append(df['x_act_ekf'][i])
        bikes[id].y_list.append(df['y_act_ekf'][i])
        bikes[id].segment.append(df['segment_id'][i])
        bikes[id].pos_lon.append(df['s_native'][i])
        bikes[id].pos_lat.append(df['d_native'][i])
        bikes[id].speed_lon.append(df['s_dot'][i]/3.6)
        bikes[id].acc_lon.append(df['s_ddot'][i])
        bikes[id].speed_lat.append(df['d_dot'][i]/3.6)
        bikes[id].acc_lat.append(df['d_ddot'][i])
        bikes[id].in_bike_lane.append(df['in_bike_lane'][i])
        bikes[id].reverse.append(df['is_reverse'][i])

    return bikes
