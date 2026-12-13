
import streamlit as st
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import random
import math
from datetime import datetime

# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="SWARM-SYNC",
    page_icon="🚁",
    layout="wide"
)

st.markdown("""
<style>
    .main {
        background-color: #111111;
    }

    div[data-testid="stMetric"] {
        background-color: #222222;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #333333;
    }

    div.stButton > button {
        border-radius: 8px;
        font-weight: 600;
    }

    .status-active {
        color: #00cc66;
        font-weight: bold;
    }

    .status-failed {
        color: #ff4444;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)


# =====================================================
# 2. HEADER
# =====================================================

st.title("🚁 SWARM-SYNC")

st.subheader(
    "Decentralized Multi-Agent Drone Coordination"
)

st.caption(
    "Autonomous Logistics Simulation Platform"
)

st.divider()


# =====================================================
# 3. INITIAL DATA
# =====================================================

def create_drones():

    return [
        {
            "id": f"DRONE-{i}",
            "battery": random.randint(70, 100),
            "x": random.randint(1, 10),
            "y": random.randint(1, 10),
            "status": "Active",
            "tasks": []
        }
        for i in range(1, 6)
    ]


def create_tasks():

    return [
        {
            "id": f"TASK-{i}",
            "x": random.randint(1, 10),
            "y": random.randint(1, 10),
            "priority": random.choice(
                ["Normal", "Urgent"]
            ),
            "status": "Pending",
            "assigned": None
        }
        for i in range(1, 11)
    ]


# =====================================================
# 4. SESSION STATE
# =====================================================

if "drones" not in st.session_state:
    st.session_state.drones = create_drones()

if "tasks" not in st.session_state:
    st.session_state.tasks = create_tasks()

if "events" not in st.session_state:
    st.session_state.events = [
        "SWARM-SYNC system initialized."
    ]

if "completed" not in st.session_state:
    st.session_state.completed = 0


def add_event(message):

    timestamp = datetime.now().strftime("%H:%M:%S")

    st.session_state.events.append(
        f"[{timestamp}] {message}"
    )


# =====================================================
# 5. HELPER FUNCTIONS
# =====================================================

def get_drone(drone_id):

    return next(
        (
            d for d in st.session_state.drones
            if d["id"] == drone_id
        ),
        None
    )


def get_task(task_id):

    return next(
        (
            t for t in st.session_state.tasks
            if t["id"] == task_id
        ),
        None
    )


def calculate_distance(drone, task):

    return math.sqrt(
        (drone["x"] - task["x"]) ** 2
        +
        (drone["y"] - task["y"]) ** 2
    )


# =====================================================
# 6. DRONE BIDDING ALGORITHM
# =====================================================

def calculate_bid(drone, task):

    if drone["status"] != "Active":
        return float("inf")

    if drone["battery"] < 20:
        return float("inf")

    distance = calculate_distance(drone, task)

    battery_penalty = (
        100 - drone["battery"]
    ) * 0.08

    workload_penalty = len(drone["tasks"]) * 2

    priority_bonus = (
        -3 if task["priority"] == "Urgent" else 0
    )

    return (
        distance
        + battery_penalty
        + workload_penalty
        + priority_bonus
    )


# =====================================================
# 7. TASK ALLOCATION
# =====================================================

def allocate_tasks():

    allocated = 0

    for task in st.session_state.tasks:

        if task["status"] != "Pending":
            continue

        bids = []

        for drone in st.session_state.drones:

            bid = calculate_bid(drone, task)

            if bid != float("inf"):
                bids.append((bid, drone))

        if not bids:

            add_event(
                f"No available drone for {task['id']}."
            )

            continue

        winning_bid, winner = min(
            bids,
            key=lambda item: item[0]
        )

        winner["tasks"].append(task["id"])

        task["assigned"] = winner["id"]

        task["status"] = "Assigned"

        allocated += 1

        add_event(
            f"{winner['id']} assigned to {task['id']}."
        )

    if allocated > 0:

        add_event(
            f"{allocated} tasks successfully allocated."
        )

    else:

        add_event(
            "No pending tasks available for allocation."
        )

    return allocated


# =====================================================
# 8. AUTOMATIC TASK REASSIGNMENT
# =====================================================

def simulate_failure(drone_id):

    failed_drone = get_drone(drone_id)

    if not failed_drone:
        return

    if failed_drone["status"] == "Failed":
        return

    failed_drone["status"] = "Failed"

    unfinished_tasks = list(
        failed_drone["tasks"]
    )

    failed_drone["tasks"] = []

    add_event(
        f"ALERT: {drone_id} has FAILED!"
    )

    add_event(
        f"{len(unfinished_tasks)} tasks require reassignment."
    )

    # Return unfinished tasks to pending state

    for task_id in unfinished_tasks:

        task = get_task(task_id)

        if task:

            task["status"] = "Pending"

            task["assigned"] = None

    # Automatically allocate pending tasks

    allocate_tasks()

    # Verify reassignment results

    for task_id in unfinished_tasks:

        task = get_task(task_id)

        if task and task["status"] == "Assigned":

            add_event(
                f"REASSIGNED: {task_id} -> {task['assigned']}"
            )

        else:

            add_event(
                f"WARNING: {task_id} could not be reassigned."
            )


# =====================================================
# 9. MANUAL TASK REASSIGNMENT
# =====================================================

def reassign_task(task_id, new_drone_id):

    task = get_task(task_id)

    new_drone = get_drone(new_drone_id)

    if not task or not new_drone:
        return False

    if task["status"] != "Assigned":
        add_event(
            f"Cannot reassign {task_id}: task is not assigned."
        )
        return False

    if new_drone["status"] != "Active":
        add_event(
            f"Cannot reassign to {new_drone_id}: drone is unavailable."
        )
        return False

    if new_drone["battery"] < 20:
        add_event(
            f"Cannot reassign to {new_drone_id}: low battery."
        )
        return False

    old_drone = get_drone(task["assigned"])

    if old_drone:

        if task_id in old_drone["tasks"]:
            old_drone["tasks"].remove(task_id)

    new_drone["tasks"].append(task_id)

    task["assigned"] = new_drone_id

    add_event(
        f"MANUAL REASSIGNMENT: {task_id} "
        f"moved to {new_drone_id}."
    )

    return True


# =====================================================
# 10. COMPLETE DELIVERY
# =====================================================

def complete_delivery(task_id):

    task = get_task(task_id)

    if not task:
        return False

    if task["status"] != "Assigned":
        return False

    drone = get_drone(task["assigned"])

    if not drone or drone["status"] != "Active":
        add_event(
            f"Cannot complete {task_id}: assigned drone unavailable."
        )
        return False

    task["status"] = "Completed"

    if task_id in drone["tasks"]:
        drone["tasks"].remove(task_id)

    # Move drone to delivery location

    drone["x"] = task["x"]
    drone["y"] = task["y"]

    # Battery consumption

    drone["battery"] = max(
        0,
        drone["battery"] - 10
    )

    st.session_state.completed += 1

    add_event(
        f"{task_id} successfully completed by {drone['id']}."
    )

    return True


# =====================================================
# 11. RESET SIMULATION
# =====================================================

def reset_simulation():

    st.session_state.drones = create_drones()

    st.session_state.tasks = create_tasks()

    st.session_state.events = [
        "SWARM-SYNC simulation has been reset."
    ]

    st.session_state.completed = 0


# =====================================================
# 12. SIDEBAR CONTROLS
# =====================================================

st.sidebar.title("🎮 Simulation Controls")

st.sidebar.caption("Manage your drone fleet")


if st.sidebar.button(
    "🔄 Reset Simulation",
    use_container_width=True
):

    reset_simulation()

    st.rerun()


if st.sidebar.button(
    "📦 Allocate Tasks",
    use_container_width=True
):

    allocate_tasks()

    st.rerun()


st.sidebar.divider()


# =====================================================
# 13. DRONE FAILURE CONTROL
# =====================================================

st.sidebar.subheader("🚨 Drone Failure Simulation")

active_drones = [
    d["id"]
    for d in st.session_state.drones
    if d["status"] == "Active"
]

if active_drones:

    selected_drone = st.sidebar.selectbox(
        "Select Drone",
        active_drones,
        key="failure_drone"
    )

    if st.sidebar.button(
        "🚨 Simulate Failure",
        use_container_width=True
    ):

        simulate_failure(selected_drone)

        st.rerun()

else:

    st.sidebar.warning(
        "No active drones available."
    )


st.sidebar.divider()


# =====================================================
# 14. MANUAL REASSIGNMENT CONTROL
# =====================================================

st.sidebar.subheader("🔁 Task Reassignment")

assigned_tasks = [
    t["id"]
    for t in st.session_state.tasks
    if t["status"] == "Assigned"
]

available_drones = [
    d["id"]
    for d in st.session_state.drones
    if d["status"] == "Active"
    and d["battery"] >= 20
]

if assigned_tasks and available_drones:

    selected_reassign_task = st.sidebar.selectbox(
        "Select Task to Reassign",
        assigned_tasks,
        key="reassign_task"
    )

    current_task = get_task(selected_reassign_task)

    eligible_drones = [
        drone_id
        for drone_id in available_drones
        if drone_id != current_task["assigned"]
    ]

    if eligible_drones:

        selected_new_drone = st.sidebar.selectbox(
            "Assign to New Drone",
            eligible_drones,
            key="new_drone"
        )

        if st.sidebar.button(
            "🔁 Reassign Task",
            use_container_width=True
        ):

            reassign_task(
                selected_reassign_task,
                selected_new_drone
            )

            st.rerun()

    else:

        st.sidebar.info(
            "No alternative drone available."
        )

else:

    st.sidebar.info(
        "No assigned tasks or available drones."
    )


st.sidebar.divider()


# =====================================================
# 15. DELIVERY COMPLETION CONTROL
# =====================================================

st.sidebar.subheader("✅ Delivery Completion")

if assigned_tasks:

    selected_task = st.sidebar.selectbox(
        "Select Task to Complete",
        assigned_tasks,
        key="complete_task"
    )

    if st.sidebar.button(
        "✅ Complete Delivery",
        use_container_width=True
    ):

        complete_delivery(selected_task)

        st.rerun()

else:

    st.sidebar.info(
        "No assigned tasks available."
    )


# =====================================================
# 16. DASHBOARD METRICS
# =====================================================

drones = st.session_state.drones

tasks = st.session_state.tasks

active_count = sum(
    d["status"] == "Active"
    for d in drones
)

failed_count = sum(
    d["status"] == "Failed"
    for d in drones
)

pending_count = sum(
    t["status"] == "Pending"
    for t in tasks
)

assigned_count = sum(
    t["status"] == "Assigned"
    for t in tasks
)

completed_count = sum(
    t["status"] == "Completed"
    for t in tasks
)


st.header("📊 System Dashboard")

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric(
    "Total Drones",
    len(drones)
)

col2.metric(
    "Active Drones",
    active_count
)

col3.metric(
    "Pending Tasks",
    pending_count
)

col4.metric(
    "Assigned Tasks",
    assigned_count
)

col5.metric(
    "Completed",
    completed_count
)


# Additional metrics

m1, m2, m3 = st.columns(3)

m1.metric(
    "Failed Drones",
    failed_count
)

m2.metric(
    "Total Tasks",
    len(tasks)
)

m3.metric(
    "Completion Rate",
    f"{(completed_count / len(tasks)) * 100:.0f}%"
)


st.divider()


# =====================================================
# 17. DRONE FLEET MONITORING
# =====================================================

st.header("🚁 Drone Fleet Monitoring")

drone_data = []

for drone in drones:

    drone_data.append({

        "Drone ID": drone["id"],

        "Battery": f"{drone['battery']}%",

        "Location": (
            f"({drone['x']}, {drone['y']})"
        ),

        "Status": drone["status"],

        "Assigned Tasks": len(drone["tasks"])

    })


st.dataframe(
    pd.DataFrame(drone_data),
    width="stretch",
    hide_index=True
)


# =====================================================
# 18. DELIVERY MANAGEMENT
# =====================================================

st.header("📦 Delivery Management")

task_data = []

for task in tasks:

    task_data.append({

        "Task ID": task["id"],

        "Priority": task["priority"],

        "Status": task["status"],

        "Assigned Drone": (
            task["assigned"] or "Unassigned"
        ),

        "Location": (
            f"({task['x']}, {task['y']})"
        )

    })


st.dataframe(
    pd.DataFrame(task_data),
    width="stretch",
    hide_index=True
)


# =====================================================
# 19. COMMUNICATION NETWORK
# =====================================================

st.header("🌐 Drone Communication Network")

G = nx.Graph()

for drone in drones:

    G.add_node(
        drone["id"],
        status=drone["status"]
    )


# Active drones communicate with each other

active_ids = [
    d["id"]
    for d in drones
    if d["status"] == "Active"
]

for i in range(len(active_ids)):

    for j in range(i + 1, len(active_ids)):

        G.add_edge(
            active_ids[i],
            active_ids[j]
        )


fig, ax = plt.subplots(figsize=(10, 6))

positions = nx.spring_layout(
    G,
    seed=42,
    k=1.5
)

colors = [

    "green"
    if G.nodes[node]["status"] == "Active"
    else "red"

    for node in G.nodes

]

nx.draw_networkx(
    G,
    positions,
    ax=ax,
    with_labels=True,
    node_color=colors,
    node_size=2300,
    font_color="white",
    font_weight="bold",
    font_size=9,
    edge_color="gray",
    width=2
)

ax.set_title(
    "SWARM-SYNC Drone Network",
    fontsize=14,
    color="white"
)

ax.set_facecolor("#111111")

fig.patch.set_facecolor("#111111")

ax.axis("off")

st.pyplot(fig)

plt.close(fig)

st.caption(
    "🟢 Active Drone     🔴 Failed Drone"
)


# =====================================================
# 20. BATTERY MONITORING
# =====================================================

st.header("🔋 Drone Battery Monitoring")

battery_cols = st.columns(len(drones))

for i, drone in enumerate(drones):

    with battery_cols[i]:

        st.write(f"**{drone['id']}**")

        st.progress(
            drone["battery"] / 100
        )

        st.write(
            f"{drone['battery']}%"
        )


# =====================================================
# 21. SYSTEM EVENT LOG
# =====================================================

st.header("📡 System Event Log")

if st.session_state.events:

    for event in reversed(
        st.session_state.events[-30:]
    ):

        st.write("•", event)

else:

    st.info("No system events available.")


# =====================================================
# 22. FOOTER
# =====================================================

st.divider()

st.caption(
    "🚁 SWARM-SYNC | Decentralized Multi-Agent "
    "Drone Coordination | Version 2.0"
)

st.caption(
    "Autonomous Logistics Simulation Platform"
)
