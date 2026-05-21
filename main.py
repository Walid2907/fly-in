from parser import Map_parser
from Errors import MapError, PathError
from Graph import Graph
from path_finder import Pathfinder
from sim import sim
import sys

if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            sys.stderr.write("Usage: python3 main,py <map_file_path>\n")
            sys.exit(1)
        file_path = sys.argv[1]

        # parse the Map
        parsed = Map_parser(file_path)
        # get the parsed data
        data = parsed.parser()
        graph = Graph(data)
        pathfinder = Pathfinder(graph)
        pathfinder.loop()
        routes = graph.routes
        if not routes:
            print("No routes found!")
            sys.exit()
        # Build the visualization
        simulation = sim(graph)
        simulation.output_formater()
        simulation.visualizer(routes, data)

    except (MapError, PathError) as e:
        print(e)
