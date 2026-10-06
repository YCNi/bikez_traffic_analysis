
#%%
from prepare_input import prepare_input
from max_speed import compute_max_speed_for_all
from aggregate import aggregate_results

#%%
prepare_input()

#%%
compute_max_speed_for_all(headway_thres=8) # 0 if segment_role == 'departure', otherwise, determine in headway.py

#%%
aggregate_results()
