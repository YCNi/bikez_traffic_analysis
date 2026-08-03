
class agent():
    
    def __init__(self, id, veh_type, entry, movement):
        self.id = id
        self.veh_type = veh_type
        self.entry = entry
        self.movement = movement
        self.time = []
        self.x_list = []
        self.y_list = []
        self.segment = []
        self.pos_lon = []
        self.pos_lat = []
        self.speed_lon = []
        self.acc_lon = []
        self.speed_lat = []
        self.acc_lat = []
        self.in_bike_lane = []
        self.car_lane = []
        self.reverse = []

if __name__ == "__main__":
    print('Object file')
