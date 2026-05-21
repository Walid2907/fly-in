from Graph import Graph
from models import Zone
from typing import Dict, List, Set, Tuple
from Errors import PathError
import heapq


class Pathfinder:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        # Reservation table for zones:
        # (zone, time_step) → number of drones already
        # gonna be filled by update_reserved()
        self.node_reservations: Dict[Tuple[Zone, int], int] = {}
        # Reservation table for edges: (connection, time_step) → drones
        self.edge_reservations: Dict[Tuple[frozenset[Zone], int], int] = {}
        # Max time allowed to prevent infinite loops when drones get trapped
        self.max_time_allowed = 1000

    def is_reserved(self, zone: Zone, time: int) -> bool:
        '''
        Check whether a zone is fully occupied at a given time step.

        Params:
        zone : Zone
            The candidate zone to test.
        time : int
            The absolute time step at which the drone would arrive.

        Return :
        bool
            ``True``  → the slot is full
            ``False`` → at least one spot is free
        '''
        capacity = zone.effective_capacity()
        reserved = self.node_reservations.get((zone, time), 0)
        return reserved >= capacity

    def is_edge_reserved(self, zone1: Zone,
                         zone2: Zone,
                         time: int, connection) -> bool:
        """
        Check whether a connection is fully occupied at a given time step.
        """
        capacity = connection.max_link_capacity
        conn_key = frozenset([zone1, zone2])
        reserved = self.edge_reservations.get((conn_key, time), 0)
        return reserved >= capacity

    def dijkstra(self, start_time: int = 0) -> List[Tuple[Zone, int]]:
        '''
        Find the earliest-arrival path from ``graph.start`` to ``graph.end``
        that respects all existing reservations, starting at ``start_time``.
        '''

        start = self.graph.start
        end = self.graph.end

        '''
        a dictionary that contains node-value pairs.
        This dictionary gets updated every time we visit
        a node and its neighbors.
        the initial values of all nodes are set to
        infinity while the source’s value is 0.
        '''

        distances: Dict[Tuple[Zone, int], int] = {}

        '''
        dictionary contains the immediate parent of each node
        involved in the shortest path to the source.
        '''
        parent: Dict[Tuple[Zone, int], Tuple[Zone, int] | None] = {}
        start_state = (start, start_time)
        distances[start_state] = start_time
        parent[start_state] = None

        # Priority Queue: (current_distance,
        #                  tie-breaker counter,
        #                  Zone, current_time)
        # the tier breaker is for avoiding the comparison
        # while being sorted in the queue
        pq: List[tuple[int, int, Zone, int]] = []
        # initializing the tie-breaker it will +1 for each zone
        counter = 0

        heapq.heappush(pq, (start_time, counter, start, start_time))
        # the already visited zones
        # is a set for easier search
        visited: Set[Tuple[Zone, int]] = set()

        while pq:
            current_distance, _, current_zone, current_time = heapq.heappop(pq)
            state = (current_zone, current_time)

            # skip that zone if already visited
            if state in visited:
                continue
            # if not add it to the visited
            visited.add(state)

            # if we Reached the end we can reconstruct the path and return it
            if current_zone == end:
                path = []
                curr = state
                while curr is not None:
                    path.append(curr)
                    curr = parent[curr]
                path.reverse()
                return path
            # safety check to not fall in in infint loops
            if current_time > self.max_time_allowed:
                continue

            # Check neighbors including the WAIT action
            neighbors_to_check = []

            # 1. Wait action: Drone stays in current zone for 1 time step
            neighbors_to_check.append((current_zone, current_time + 1))

            # 2. Move actions: Drone moves to an adjacent zone
            for neighbor, connection in self.graph.adjacency[current_zone]:
                # calculate the new time to reach
                move_time = current_time + neighbor.movement_cost
                ####################
                edge_full = False
                for t in range(current_time, move_time):
                    if self.is_edge_reserved(current_zone,
                                             neighbor, t, connection):
                        edge_full = True
                        break

                if edge_full:
                    continue
                # then append it as checked
                neighbors_to_check.append((neighbor, move_time))

            for neighbor_zone, new_time in neighbors_to_check:
                # loop throught the checked neighbors
                # Discard neighbor if that zone is fully occupied at 'new_time'
                if self.is_reserved(neighbor_zone, new_time):
                    continue

                new_state = (neighbor_zone, new_time)

                # Check if this new path is shorter/faster
                # if yes update the distance and save the parent
                if new_time < distances.get(new_state, float('inf')):
                    distances[new_state] = new_time
                    parent[new_state] = state
                    counter += 1
                    heapq.heappush(pq, (new_time, counter,
                                        neighbor_zone, new_time))
        return []

    def update_reserved(self, path: List[Tuple[Zone, int]]):
        '''
        after finding the path this function is used
        to increment the amount of drones
        in that each zone of the zones of path at the right time line
        '''
        for i in range(len(path)):
            zone, time = path[i]

            # 1. Reserve the zone
            self.node_reservations[(zone, time)] = (
                    self.node_reservations.get((zone, time), 0) + 1)

            # 2. Reserve the Edge (if we came from somewhere)
            if i > 0:
                prev_zone, prev_time = path[i-1]
                if prev_zone != zone:
                    conn_key = frozenset([prev_zone, zone])
                    # Reserve the edge for all turns we are on it
                    for t in range(prev_time, time):
                        self.edge_reservations[(conn_key, t)] = (
                                self.edge_reservations.get((conn_key,
                                                            t), 0) + 1)

    def loop(self):
        drones = self.graph.nb_drones
        for i in range(drones):
            # 1. Calculate the optimal path for
            # each Drone avoiding existing reservations
            # (avoid collision)
            path_with_times = self.dijkstra(start_time=0)

            if not path_with_times:
                raise PathError("could not find a path!")

            # 2. append the path to my list of paths
            # where the index of the list in that route is the id of the drone
            self.graph.routes.append(path_with_times)

            # 3. Reserve the zones in space-time so the next drone avoids them
            self.update_reserved(path_with_times)
