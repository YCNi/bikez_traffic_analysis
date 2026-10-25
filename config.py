
import pickle

from tools import find_segment_role

location = 3
v_type = 'vehicles' # bikes or vehicles
dates = ['2025-06-16','2025-06-17'] # '2025-06-16','2025-06-17','2025-09-29','2025-09-30'
time_slots = ['AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6'] # 'AM1','AM2','AM3','AM4','AM5','AM6','PM1','PM2','PM3','PM4','PM5','PM6'
# movement = None
segment = 'Gessnerbr'
bound = 'EB'
intersection_type = 'signalized' # signalized or unsignalized
lane_id = 1 # 'b' for bike lane or 'number' of car lane

file_directory = "C:\\Users\\yingni\\Documents\\BikeZ_data_published\\"

registry = pickle.load(open(file_directory +"registry_files\\registry_location" + repr(location) + ".pkl", 'rb'))
geometry_store = registry['geometry_store']
segment_registry = registry['segment_registry']
movement_registry = registry['movement_registry']
#print(segment_registry)

segment_bound = segment + '_' + bound
segment_role = find_segment_role(movement_registry,segment_bound)
#segment_role = 'approach'
#print(segment_role)
#print(segment_registry[segment_bound])

s_stop_adjust = 0
# 's_quaibr_west_T2_stop'

#-----------------------------------------------------------------------------

is_forward = segment_registry[segment_bound]['is_forward']
#print(is_forward)

if lane_id == 'b':
    lane_width = segment_registry[segment_bound]['bike_lane']['w_bike']
else:
    lane_width = 1 # no normalization

output_directory = "C:\\Users\\yingni\\Documents\\BikeZ_data_output\\location" + repr(location) + "\\" + v_type + "\\" + segment_bound + "\\lane_" + repr(lane_id) + "\\"

#print('geometry_store',geometry_store.keys())
#print('segment_registry',segment_registry.keys())
#print('movement_registry',movement_registry.keys())
