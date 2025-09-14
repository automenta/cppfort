import json
import argparse
from pathlib import Path
import networkx as nx
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
import numpy as np

# Note: Requires 'sentence-transformers' for semantic similarity; add to requirements if needed

def load_artifacts(json_path):
    """Load collected artifacts from JSON."""
    with open(json_path, 'r') as f:
        return json.load(f)

def build_decision_graph(artifacts):
    """Build NetworkX graph for self/neighbor decisions."""
    G = nx.DiGraph()
    
    # Add nodes from files and code entities (orbits)
    for file_art in artifacts['files']:
        file_node = file_art['file']
        G.add_node(file_node, type='file', self_state=file_art)  # 'self' = current file state
        
        # Add orbit nodes as sub-entities
        for orbit_type, nodes in file_art['orbits'].items():
            for node in nodes:
                orbit_id = f"{file_node}:{node}"
                G.add_node(orbit_id, type='orbit', subtype=orbit_type)
                G.add_edge(file_node, orbit_id, relation='contains', decision='self_orbit_def')
        
        # Add include edges (self decisions: dependencies)
        for inc in file_art['includes']:
            inc_node = f"include:{inc}"
            G.add_node(inc_node, type='include')
            G.add_edge(file_node, inc_node, relation='includes', decision='self_include', confidence=1.0)
        
        # Add error decisions (raised/lowered)
        for err in file_art['errors']:
            err_id = f"{file_node}:err_line{err['line']}"
            G.add_node(err_id, type='error', details=err)
            G.add_edge(file_node, err_id, relation='has_error', decision='self_error_raised' if err['raised'] else 'self_error_lowered')
    
    # Neighbor connections: Semantic similarity between files (e.g., shared includes/orbits)
    model = SentenceTransformer('all-MiniLM-L6-v2')  # Lightweight embedder
    file_descriptions = []
    file_paths = []
    for file_art in artifacts['files']:
        # Simple desc: join key elements
        desc = f"File: {file_art['file']} | Orbits: {list(file_art['orbits'].keys())} | Includes: {file_art['includes'][:3]} | Errors: {len(file_art['errors'])}"
        file_descriptions.append(desc)
        file_paths.append(file_art['file'])
    
    if len(file_descriptions) > 1:
        embeddings = model.encode(file_descriptions)
        similarity_matrix = cosine_similarity(embeddings)
        
        for i in range(len(file_paths)):
            for j in range(i+1, len(file_paths)):
                sim = float(similarity_matrix[i][j])  # Convert to Python float
                if sim > 0.5:  # Threshold for 'neighbor'
                    src, tgt = file_paths[i], file_paths[j]
                    G.add_edge(src, tgt, relation='similar_to', decision='neighbor_pattern', weight=sim)
                    G.add_edge(tgt, src, relation='similar_to', decision='neighbor_pattern', weight=sim)
    
    # Add thermal path edges from global parse
    if 'global_parse' in artifacts:
        for path_type, paths in artifacts['global_parse']['thermal_paths'].items():
            for src, tgt in paths:
                # Map to file nodes if possible; simplified
                G.add_edge(src, tgt, relation='thermal_flow', decision=f'{path_type}_path', style=path_type)
    
    return G

def export_graph(G, output_path):
    """Export graph to JSON for training (nodes/edges with decisions)."""
    # Ensure all values are JSON serializable
    nodes_data = {}
    for node, data in G.nodes(data=True):
        nodes_data[node] = {k: v for k, v in data.items() if not isinstance(v, np.ndarray)}  # Skip arrays if any
    
    edges_data = []
    for u, v, data in G.edges(data=True):
        edge_data = {k: float(v) if isinstance(v, np.float32) else v for k, v in data.items()}
        edges_data.append({'from': u, 'to': v, 'data': edge_data})
    
    graph_data = {
        'nodes': nodes_data,
        'edges': edges_data
    }
    with open(output_path, 'w') as f:
        json.dump(graph_data, f, indent=2)
    print(f'Exported decision graph to {output_path}. Nodes: {G.number_of_nodes()}, Edges: {G.number_of_edges()}')

def main():
    parser = argparse.ArgumentParser(description='Build decision tracking graph for HRM from cpp2 artifacts.')
    parser.add_argument('--artifacts', default='dataset/cpp2_harness/cpp2_artifacts.json', help='Path to artifacts JSON')
    parser.add_argument('--output', default='dataset/cpp2_harness/decision_graph.json', help='Output graph JSON')
    args = parser.parse_args()
    
    artifacts = load_artifacts(args.artifacts)
    G = build_decision_graph(artifacts)
    output_path = Path(args.output)
    output_path.parent.mkdir(exist_ok=True, parents=True)
    export_graph(G, str(output_path))

if __name__ == '__main__':
    main()
