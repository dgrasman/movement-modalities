import osmnx as ox
import networkx as nx
import random
import pandas as pd
import math


print("Starting Denver VKT Analysis...")

# location
place_name = "Denver, Colorado, USA" 


G1 = ox.graph_from_place(
    place_name, 
    network_type='drive' 
)

print(f"Loaded G1 for {place_name} with {len(G1.nodes)} nodes.")

# Create network G1 and G2

# Filter G1 to its largest STRONGLY connected component (SCC) for sampling
# make sure all nodes are mutually reachable in G1
largest_scc_nodes = max(nx.strongly_connected_components(G1), key=len)
G1_filtered = G1.subgraph(largest_scc_nodes) 
G1 = G1_filtered 

# Make G2 undirected for bi-directionality 
G2 = G1.to_undirected() 

print(f"G1 Nodes (Filtered SCC): {len(G1.nodes)}, G1 Edges: {len(G1.edges)}")
print(f"G2 Nodes (Undirected): {len(G2.nodes)}, G2 Edges: {len(G2.edges)}") 

# random trips

all_nodes_for_sampling = list(G1.nodes)
N_TRIPS = 1000  
random.seed(42) 

if len(all_nodes_for_sampling) < N_TRIPS * 2:
    N_TRIPS = len(all_nodes_for_sampling) // 2
    print(f"Reduced N_TRIPS to {N_TRIPS} due to limited nodes in SCC.")

# select N_TRIPS Origin-Destination pairs from the SCC nodes
od_pairs = random.sample(all_nodes_for_sampling, k=N_TRIPS * 2)

# store results
results = pd.DataFrame({
    'origin': od_pairs[:N_TRIPS],
    'dest': od_pairs[N_TRIPS:]
})

# Prepare lists to store the results
vkt_g1 = []
vkt_g2 = []

print(f"\nStarting simulation: Calculating {N_TRIPS} shortest paths")

# shortest path simulation

def get_distance(G, u, v):
    """Calculates the shortest path distance using NetworkX's robust path_weight."""
    try:
        # shortest route by length
        route = ox.shortest_path(G, u, v, weight='length')
        
        if route and len(route) > 1:
            # NetworkX function to calculate total length along the path
            distance = nx.classes.function.path_weight(G, route, weight="length")
            return distance
        return None
    except:
        return None

# Iterate over each trip
for index, row in results.iterrows():
    vkt_g1.append(get_distance(G1, row['origin'], row['dest']))
    vkt_g2.append(get_distance(G2, row['origin'], row['dest']))

results['vkt_g1_meters'] = vkt_g1
results['vkt_g2_meters'] = vkt_g2

print("Simulation complete.")


# keep only trips that successfully completed on both networks
clean_results = results.dropna(subset=['vkt_g1_meters', 'vkt_g2_meters'])
n_clean = len(clean_results)

if n_clean > 0:
    # mean trip distance
    mean_g1 = clean_results['vkt_g1_meters'].mean()
    mean_g2 = clean_results['vkt_g2_meters'].mean()

    # surplus distance
    surplus_distance = mean_g1 - mean_g2
    percent_increase = (surplus_distance / mean_g2) * 100

    print("\n--- City VKT ANALYSIS RESULTS (Randomized Trips) ---")
    print(f"Sample size (Completed Trips): {n_clean} / {N_TRIPS}")
    print(f"Mean Trip VKT (G1, One-Way Network): {mean_g1:,.0f} meters")
    print(f"Mean Trip VKT (G2, Two-Way Network): {mean_g2:,.0f} meters")
    print(f"Average Surplus Distance: {surplus_distance:,.0f} meters")
    print(f"\nOne-way streets increase trips by: {percent_increase:.2f}%")
else:
    print("Whoops, something weird happened")