from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import osmnx as ox
import networkx as nx
import time

app = FastAPI()

# Allow frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load road network once (FAST)
print("Loading road network...")
G = ox.graph_from_place("Jaipur, Rajasthan, India", network_type="drive")
G = ox.add_edge_speeds(G)
G = ox.add_edge_travel_times(G)
print("Graph loaded!")

# Request model
class RouteRequest(BaseModel):
    start_lat: float
    start_lon: float
    end_lat: float
    end_lon: float


def nodes_to_coords(path):
    """Convert graph nodes → lat/lon list"""
    return [(G.nodes[n]["y"], G.nodes[n]["x"]) for n in path]


@app.post("/route")
def route(data: RouteRequest):
    # Find nearest graph nodes
    start_node = ox.distance.nearest_nodes(G, data.start_lon, data.start_lat)
    end_node = ox.distance.nearest_nodes(G, data.end_lon, data.end_lat)

    # -------- Dijkstra --------
    t1 = time.time()
    dijkstra_path = nx.shortest_path(G, start_node, end_node, weight="travel_time")
    dijkstra_time = (time.time() - t1) * 1000  # ms

    # -------- Bidirectional Dijkstra --------
    t2 = time.time()
    bidir_path = nx.bidirectional_dijkstra(G, start_node, end_node, weight="travel_time")[1]
    bidir_time = (time.time() - t2) * 1000  # ms

    return {
        "dijkstra": {
            "coords": nodes_to_coords(dijkstra_path),
            "time_ms": round(dijkstra_time, 2),
        },
        "bidir": {
            "coords": nodes_to_coords(bidir_path),
            "time_ms": round(bidir_time, 2),
        },
    }
