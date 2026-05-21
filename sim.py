from Graph import Graph
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.animation as animation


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
                    turns_output[t].append(f"D{drone_id}-"
                                           f"{prev_z.name}-{curr_z.name}")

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

    def visualizer(self, routes, data):
        max_time = max(route[-1][1] for route in routes)

        plt.rcParams['toolbar'] = 'None'
        fig, ax = plt.subplots(figsize=(18, 14))
        fig.patch.set_facecolor('#1a1a2e')
        ax.set_facecolor('#1a1a2e')
        ax.set_title(
            f"Drone Routing — {data.nb_drones} Drones\n"
            f"(Auto-playing... Use ← → to take manual control)",
            color='white', fontsize=16
        )
        ax.set_aspect('equal')
        ax.axis('off')

        SCALE = 3.0

        # Draw connections with sketch (hand-drawn wobbly lines)
        for conn in data.connections:
            x_values = [conn.zone1.x * SCALE, conn.zone2.x * SCALE]
            y_values = [conn.zone1.y * SCALE, conn.zone2.y * SCALE]
            line, = ax.plot(x_values, y_values,
                            color='white', zorder=1, linewidth=1.5,
                            alpha=0.25)
            line.set_sketch_params(scale=1.5, length=100, randomness=20)

        zone_list = list(data.zones.values())
        zone_xs = [z.x * SCALE for z in zone_list]
        zone_ys = [z.y * SCALE for z in zone_list]

        def get_zone_color(z):
            if z.color:
                if mcolors.is_color_like(z.color):
                    return z.color
                if z.color.lower() == 'rainbow':
                    return 'violet'
            if z.is_start:
                return 'limegreen'
            if z.is_end:
                return 'tomato'
            if z.zone_type.value == "blocked":
                return 'gray'
            if z.zone_type.value == "restricted":
                return 'cornflowerblue'
            return 'lightblue'

        zone_colors = [get_zone_color(z) for z in zone_list]

        ax.scatter(zone_xs, zone_ys, c=zone_colors, s=180, zorder=3)

        for z in zone_list:
            ax.text(z.x * SCALE, (z.y * SCALE) - 0.4, z.name,
                    color='white', fontsize=8, ha='center', va='top', zorder=4)

        drone_scatter = ax.scatter([], [], c='yellow', s=260, zorder=5,
                                   edgecolors='orange', linewidths=1.5)
        drone_texts = [
            ax.text(0, 0, f"{i+1}", ha='center', va='center',
                    color='black', fontsize=9, fontweight='bold', zorder=6)
            for i in range(len(routes))
        ]

        turn_text = ax.text(0.1, 1, "Turn: 0", transform=ax.transAxes,
                            color='white', fontsize=16,
                            fontweight='bold', va='center')

        current_turn = 0
        is_animating = True

        def update(current_time):
            drone_positions = []

            for i, route in enumerate(routes):
                if current_time <= route[0][1]:
                    pos_x, pos_y = (route[0][0].x *
                                    SCALE, route[0][0].y * SCALE)
                elif current_time >= route[-1][1]:
                    pos_x, pos_y = (route[-1][0].x *
                                    SCALE, route[-1][0].y * SCALE)
                else:
                    for k in range(len(route) - 1):
                        z1, t1 = route[k]
                        z2, t2 = route[k + 1]
                        if t1 <= current_time < t2:
                            if z1 == z2:
                                pos_x, pos_y = z1.x * SCALE, z1.y * SCALE
                            else:
                                progress = (current_time - t1) / (t2 - t1)
                                pos_x = (z1.x + (z2.x - z1.x) *
                                         progress) * SCALE
                                pos_y = (z1.y + (z2.y - z1.y) *
                                         progress) * SCALE
                            break

                drone_positions.append([pos_x, pos_y])
                drone_texts[i].set_position((pos_x, pos_y))

            if drone_positions:
                drone_scatter.set_offsets(drone_positions)

            turn_text.set_text(f"Turn: {current_time:.0f}")

            if not is_animating:
                fig.canvas.draw_idle()

        def anim_update(frame):
            nonlocal current_turn
            current_turn = frame
            update(current_turn)
            if current_turn == max_time:
                ax.set_title(
                    f"Drone Routing — {data.nb_drones} "
                    f"Drones\n(Finished. Use arrows to move)",
                    color='white', fontsize=16
                )

        def on_key(event):
            nonlocal current_turn, is_animating
            if is_animating and ani and ani.event_source:
                ani.event_source.stop()
                is_animating = False
                ax.set_title(
                    f"Drone Routing — {data.nb_drones} "
                    f"Drones\n(Manual Mode. Use arrows)",
                    color='white', fontsize=16
                )

            if event.key == 'right':
                current_turn = min(current_turn + 1.0, max_time)
                update(current_turn)
            elif event.key == 'left':
                current_turn = max(current_turn - 1.0, 0)
                update(current_turn)

        fig.canvas.mpl_connect('key_press_event', on_key)

        ani = animation.FuncAnimation(fig, anim_update,
                                      frames=int(max_time) + 1,
                                      interval=800, repeat=False)

        plt.tight_layout()
        plt.show()
