from Graph import Graph

class sim:
    def __init__(self, graph: Graph):
        self.graph = graph
        
    def output_formater(self):
        max_turn = 0
        turns_output = {}

        for drone_idx, path_with_times in enumerate(self.graph.routes):
            drone_id = drone_idx + 1
            
            for k in range(1, len(path_with_times)):
                prev_z, prev_t = path_with_times[k-1]
                curr_z, curr_t = path_with_times[k]
                
                # If waiting, drone doesn't move, so omit it
                if prev_z == curr_z:
                    continue
                
                # In flight
                for t in range(prev_t + 1, curr_t):
                    if t not in turns_output:
                        turns_output[t] = []
                    turns_output[t].append(f"D{drone_id}-{prev_z.name}-{curr_z.name}")
                
                # Arrives
                if curr_t not in turns_output:
                    turns_output[curr_t] = []
                turns_output[curr_t].append(f"D{drone_id}-{curr_z.name}")
                
                if curr_t > max_turn:
                    max_turn = curr_t
                    
        # Print step-by-step
        for t in range(1, max_turn + 1):
            if t in turns_output and turns_output[t]:
                print(" ".join(turns_output[t]))
    
    def visualizer(self):
        pass