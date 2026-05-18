import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.animation as animation
import random
import sys

from parser import Map_parser
from Graph import Graph
from path_finder import Pathfinder


# =========================================================
# MATPLOTLIB SETTINGS
# =========================================================

# REMOVE TOOLBAR
mpl.rcParams['toolbar'] = 'None'

# AVOID XKCD FONT WARNINGS
mpl.rcParams['font.family'] = 'DejaVu Sans'


# =========================================================
# 1. PARSE MAP + RUN PATHFINDING
# =========================================================

map_file = (
    sys.argv[1]
    if len(sys.argv) > 1
    else "maps/easy/03_basic_capacity.txt"
)

parsed = Map_parser(map_file)
data = parsed.parser()

graph = Graph(data)

pf = Pathfinder(graph)
pf.loop()

routes = graph.routes

if not routes:
    print("No routes found!")
    sys.exit()

max_time = max(route[-1][1] for route in routes)


# =========================================================
# 2. HAND-DRAWN STYLE
# =========================================================

with plt.xkcd():

    fig, ax = plt.subplots(figsize=(18, 14))

    ax.set_title(
        f"{data.nb_drones} Drones",
        fontsize=18
    )

    ax.set_aspect('equal')

    # REMOVE AXES / GRID / BARS
    ax.axis("off")

    SCALE = 3.0


    # =====================================================
    # 3. PREPARE ZONES
    # =====================================================

    zone_list = list(data.zones.values())

    # HAND-DRAWN RANDOMIZED POSITIONS
    jittered_positions = {}

    for z in zone_list:

        jittered_positions[z.name] = (
            z.x * SCALE + random.uniform(-0.18, 0.18),
            z.y * SCALE + random.uniform(-0.18, 0.18)
        )


    # =====================================================
    # 4. DRAW CONNECTIONS
    # =====================================================

    for conn in data.connections:

        x1, y1 = jittered_positions[conn.zone1.name]
        x2, y2 = jittered_positions[conn.zone2.name]

        ax.plot(
            [x1, x2],
            [y1, y2],
            color='black',
            linewidth=2,
            alpha=0.7,
            zorder=1
        )


    # =====================================================
    # 5. ZONE COLORS
    # =====================================================

    def get_zone_color(z):

        if z.color:

            if mcolors.is_color_like(z.color):
                return z.color

            if z.color.lower() == 'rainbow':
                return 'violet'

        if z.is_start:
            return 'lightgreen'

        if z.is_end:
            return 'salmon'

        if z.zone_type.value == "blocked":
            return 'lightgray'

        if z.zone_type.value == "restricted":
            return 'khaki'

        return 'lightblue'


    zone_colors = [get_zone_color(z) for z in zone_list]

    zone_xs = [
        jittered_positions[z.name][0]
        for z in zone_list
    ]

    zone_ys = [
        jittered_positions[z.name][1]
        for z in zone_list
    ]


    # =====================================================
    # 6. DRAW ZONES
    # =====================================================

    zone_scatter = ax.scatter(
        zone_xs,
        zone_ys,
        c=zone_colors,
        s=700,                  # FIXED SIZE
        edgecolors='black',
        linewidths=2,
        zorder=2
    )


    # =====================================================
    # 7. ZONE LABELS
    # =====================================================

    for z in zone_list:

        x, y = jittered_positions[z.name]

        ax.text(
            x,
            y - 0.45,
            z.name,
            fontsize=10,
            ha='center',
            va='top',
            zorder=4
        )


    # =====================================================
    # 8. DRONES
    # =====================================================

    drone_scatter = ax.scatter(
        [],
        [],
        c='gold',
        s=350,
        edgecolors='black',
        linewidths=2,
        zorder=5
    )

    drone_texts = [

        ax.text(
            0,
            0,
            f"{i + 1}",
            ha='center',
            va='center',
            fontsize=9,
            fontweight='bold',
            zorder=6
        )

        for i in range(len(routes))
    ]


    # =====================================================
    # 9. TURN DISPLAY
    # =====================================================

    turn_text = ax.text(
        0.02,
        0.98,
        "Turn: 0",
        transform=ax.transAxes,
        fontsize=16,
        fontweight='bold',
        va='top'
    )


    # =====================================================
    # 10. ANIMATION STATE
    # =====================================================

    current_turn = 0
    is_animating = True


    # =====================================================
    # 11. UPDATE FUNCTION
    # =====================================================

    def update(current_time):

        drone_positions = []

        for i, route in enumerate(routes):

            # BEFORE START
            if current_time <= route[0][1]:

                zone = route[0][0]

                pos_x, pos_y = jittered_positions[zone.name]


            # AFTER FINISH
            elif current_time >= route[-1][1]:

                zone = route[-1][0]

                pos_x, pos_y = jittered_positions[zone.name]


            # MOVING
            else:

                for k in range(len(route) - 1):

                    z1, t1 = route[k]
                    z2, t2 = route[k + 1]

                    if t1 <= current_time < t2:

                        x1, y1 = jittered_positions[z1.name]
                        x2, y2 = jittered_positions[z2.name]

                        # WAITING
                        if z1 == z2:

                            pos_x, pos_y = x1, y1

                        # MOVING
                        else:

                            progress = (
                                (current_time - t1)
                                / (t2 - t1)
                            )

                            pos_x = x1 + (x2 - x1) * progress
                            pos_y = y1 + (y2 - y1) * progress

                        break

            drone_positions.append([pos_x, pos_y])

            drone_texts[i].set_position(
                (pos_x, pos_y)
            )


        # UPDATE DRONE POSITIONS
        if drone_positions:
            drone_scatter.set_offsets(
                drone_positions
            )


        # UPDATE TURN TEXT
        turn_text.set_text(
            f"Turn: {current_time:.1f}"
        )


        if not is_animating:
            fig.canvas.draw_idle()


    # =====================================================
    # 12. ANIMATION CALLBACK
    # =====================================================

    def anim_update(frame):

        global current_turn

        current_turn = frame

        update(current_turn)

        if current_turn == max_time:

            ax.set_title(
                f"Hand-Drawn Drone Routing - "
                f"{data.nb_drones} Drones\n(Finished)",
                fontsize=18
            )


    # =====================================================
    # 13. KEYBOARD CONTROLS
    # =====================================================

    def on_key(event):

        global current_turn
        global is_animating

        # STOP AUTO PLAY
        if is_animating and ani and ani.event_source:

            ani.event_source.stop()

            is_animating = False

            ax.set_title(
                f"Hand-Drawn Drone Routing - "
                f"{data.nb_drones} Drones\n(Manual Mode)",
                fontsize=18
            )

        # RIGHT
        if event.key == 'right':

            current_turn = min(
                current_turn + 1.0,
                max_time
            )

            update(current_turn)

        # LEFT
        elif event.key == 'left':

            current_turn = max(
                current_turn - 1.0,
                0
            )

            update(current_turn)


    fig.canvas.mpl_connect(
        'key_press_event',
        on_key
    )


    # =====================================================
    # 14. START ANIMATION
    # =====================================================

    ani = animation.FuncAnimation(
        fig,
        anim_update,
        frames=int(max_time) + 1,
        interval=800,
        repeat=False
    )

    plt.tight_layout()

    plt.show()