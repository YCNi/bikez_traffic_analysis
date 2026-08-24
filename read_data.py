
import pandas as pd
from agent_object import agent

def read_data(df):

    agents = {}

    for i in range(df.shape[0]):

        id = df['veh_id'][i]

        if (id in agents.keys()) == False:
            agents[id] = agent(id,df['veh_type'][i],df['time'][i],df['movement_key'][i])
        
        agents[id].time.append(round(df['time'][i],1))
        agents[id].x_list.append(df['x_act_ekf'][i])
        agents[id].y_list.append(df['y_act_ekf'][i])
        agents[id].segment.append(df['segment_id'][i])
        agents[id].pos_lon.append(df['s_native'][i])
        agents[id].pos_lat.append(df['d_native'][i])
        agents[id].speed_lon.append(df['s_dot'][i]/3.6)
        agents[id].acc_lon.append(df['s_ddot'][i])
        agents[id].speed_lat.append(df['d_dot'][i]/3.6)
        agents[id].acc_lat.append(df['d_ddot'][i])
        agents[id].in_bike_lane.append(df['in_bike_lane'][i])

        if 'car_lane_idx' in df.columns:
            if pd.isna(df['car_lane_idx'][i]) == True:
                agents[id].car_lane.append(None)
            else:
                agents[id].car_lane.append(df['car_lane_idx'][i])
        
        agents[id].reverse.append(df['is_reverse'][i])

    return agents
