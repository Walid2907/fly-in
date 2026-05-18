from parser import Map_parser
from Errors import MapError
from Graph import Graph
from path_finder import Pathfinder
from sim import sim
import sys

if __name__ == "__main__":
    try:
        # Determine the map file to use
        map_file = sys.argv[1] if len(sys.argv) > 1 else "/home/zues/Desktop/fly-in/maps/easy/03_basic_capacity.txt"
        
        # parse the Map
        parsed = Map_parser(map_file)
        # get the parsed data
        data = parsed.parser()
        graph = Graph(data)
        pathfinder = Pathfinder(graph)
        pathfinder.loop()
        # Build the visualization
        simulation = sim(graph)
        simulation.output_formater()

    except MapError as e:
        print(e)
    