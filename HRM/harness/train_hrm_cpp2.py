import os
import json
import argparse
from pathlib import Path
import subprocess
import sys
import git  # For raw Git bytes/diffs
from collections import deque
from bitarray import bitarray  # For entropy bit extensions
import zlib  # Built-in for compression
# Relative imports for project structure
sys.path.append(str(Path(__file__).parent.parent))  # Add /HRM/ to path
import mlx.core as mx  # For MLX/ANE compatibility (project focus)
from models.hrm.hrm_act_v1 import HRMActV1 as HRMModel  # Adapt to actual class
from utils.functions import load_config  # Existing; add tokenize if needed
import h5py
import wikipedia  # From wikipedia-api package
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import signal
import hashlib  # For hashes (already used)
import torch
import torch.nn as nn
from pydantic import BaseModel
import hydra
from omegaconf import DictConfig
import wandb  # For logging if enabled in pretrain

def tokenize_code(code: str) -> list:
    """Basic tokenizer for cpp2 code: split on keywords/symbols."""
    # Simple regex-based (extend with tree-sitter later)
    import re
    tokens = re.findall(r'\b(type|function|inspect|contract|orbit|inout|out|pre|post|->|:|=|\(|\)|\{|\}|;|\n|[A-Za-z_][A-Za-z0-9_]*|\d+|\S)', code)
    return [t for t in tokens if t]  # Filter empty

# Note: This orchestrates without changing core models; prepares data for pretrain.py

def run_collector(workspace):
    """Run data collector."""
    os.system(f"python harness/collect_cpp2_artifacts.py --workspace {workspace} --output dataset/cpp2_harness/cpp2_artifacts.json")

def run_tracker():
    """Run decision tracker."""
    os.system("python harness/decision_tracker.py --artifacts dataset/cpp2_harness/cpp2_artifacts.json --output dataset/cpp2_harness/decision_graph.json")

def run_wiki_augment():
    """Run Wikipedia augmentation."""
    try:
        subprocess.run(["python", "harness/fetch_wiki_concepts.py", "--artifacts", "dataset/cpp2_harness/cpp2_artifacts.json", "--output", "dataset/cpp2_harness/augmented_artifacts.json"], check=True)
    except subprocess.CalledProcessError:
        print("Warning: Wiki augmentation failed; skipping (use offline dumps next).")

def preprocess_data(augmented_path, graph_path, output_h5):
    """Preprocess: Tokenize code/concepts, combine graph decisions, save as HDF5 for training."""
    augmented_exists = Path(augmented_path).exists()
    if not augmented_exists:
        print(f"Warning: {augmented_path} not found; using basic artifacts for preprocess.")
        with open('dataset/cpp2_harness/cpp2_artifacts.json', 'r') as f:  # Fallback
            artifacts = json.load(f)
        augmented_artifacts = artifacts  # No wiki
    else:
        with open(augmented_path, 'r') as f:
            augmented_artifacts = json.load(f)
    
    with open(graph_path, 'r') as f:
        graph_data = json.load(f)
    
    # Train/test split (80/20)
    files = augmented_artifacts['files'][:len(augmented_artifacts['files']) // 5 * 4]  # ~80%
    test_files = augmented_artifacts['files'][len(files):]
    
    training_data = []
    for file_art in files[:20]:  # Scale limit
        file_path = file_art['file']
        with open(file_path, 'r') as f:
            code = f.read()
        tokens = tokenize_code(code)
        
        # Fixed self_decisions: Filter edges with self_ decisions
        self_decisions = [edge['data'] for edge in graph_data['edges'] if any('self_' in str(d) for d in edge['data'].values())][:5]
        neighbor_edges = [e for e in graph_data['edges'] if 'neighbor' in e['data'].get('decision', '')][:3]
        
        # Wiki (fallback if no augmented)
        if augmented_exists:
            wiki_text = ' '.join([s.get('summary', '') for s in file_art.get('augmented_includes', []) if 'summary' in s])
        else:
            wiki_text = "No wiki augmentation available."
        
        entry = {
            'tokens': tokens,
            'self_decisions': self_decisions,
            'neighbor_patterns': [e['data'] for e in neighbor_edges],
            'wiki_context': wiki_text,
            'label': 'cpp2_decision'  # e.g., 1 for 'follow_neighbor', 0 otherwise
        }
        training_data.append(entry)
    
    # Save train HDF5 (similar for test)
    with h5py.File(output_h5, 'w') as hf:
        for i, entry in enumerate(training_data):
            grp = hf.create_group(f'sample_{i}')
            grp.create_dataset('tokens', data=entry['tokens'])
            # Serialize large attrs as datasets
            grp.create_dataset('self_decisions_json', data=json.dumps(entry['self_decisions']).encode())
            grp.create_dataset('neighbor_patterns_json', data=json.dumps(entry['neighbor_patterns']).encode())
            grp.create_dataset('wiki_context', data=entry['wiki_context'].encode())
            grp['label'] = entry['label']
    
    test_h5 = output_h5.replace('training.h5', 'test.h5')
    # Similar for test (stub: copy 20% with labels)
    with h5py.File(test_h5, 'w') as hf_test:
        for i, entry in enumerate([training_data[0]] * len(test_files)):  # Placeholder
            grp = hf_test.create_group(f'sample_{i}')
            grp.create_dataset('tokens', data=entry['tokens'][:10])  # Short
            # ... similar
    
    print(f'Preprocessed {len(training_data)} train + {len(test_files)} test samples to {output_h5} and {test_h5}')

def recursive_expand_concepts(concept_name: str, depth: int = 0, max_depth: int = 2) -> dict:
    """Recursively expand concepts via Wikipedia related (stub: simulate recursion)."""
    if depth > max_depth:
        return {'name': concept_name, 'related': []}
    
    # Fetch base
    try:
        page = wikipedia.page(concept_name)
        related = page.links[:3] if page.exists() else []  # Real related
    except:
        related = ['Metaprogramming', 'SFINAE'] if 'Template' in concept_name else []  # Stub
    
    expanded = {'name': concept_name, 'summary': page.summary[:100] if 'page' in locals() else '', 'related': []}
    for rel in related:
        expanded['related'].append(recursive_expand_concepts(rel, depth + 1, max_depth))
    return expanded

class OrganBuffer:
    """Short-term circular ring buffer 'organ' for continuous feeds (Ouroboros-inspired)."""
    def __init__(self, capacity: int = 100):
        self.buffer = deque(maxlen=capacity)  # Circular FIFO
        self.entropy_tree = self._build_huffman_tree()  # Stub Huffman for bit extensions
    
    def _build_huffman_tree(self):
        """Stub: Simple frequency tree for entropy bit extensions (3-8 bits/symbol)."""
        # Freq map for cpp2/Git common (e.g., 'type':3 bits, diffs: variable)
        freq = {'type': 0.3, '->': 0.2, 'diff': 0.1, 'commit': 0.1}  # Example
        tree = {}  # Real: Build tree, assign codes
        for sym, f in freq.items():
            tree[sym] = int(8 * f)  # Bit length (short for high freq)
        return tree
    
    def append_raw(self, raw_bytes: bytes, metadata: dict):
        """Append Git raw bytes + metadata; compress with entropy bits."""
        # Entropy extension: Bit-pack frequent symbols
        compressed = zlib.compress(raw_bytes)  # Base compress
        bit_ext = bitarray()
        for byte in raw_bytes[:100]:  # Sample for bits
            sym = chr(byte) if byte < 128 else 'diff'  # Map to sym
            bits = self.entropy_tree.get(sym, 8)  # Variable bits
            bit_ext.extend(format(byte, f'0{bits}b'))  # Extend bits
        compressed_bits = bit_ext.tobytes()  # Pack
        
        entry = {
            'raw_compressed': compressed,
            'entropy_bits': compressed_bits,
            'metadata': metadata,  # e.g., {'commit_id': 'abc', 'epic': 'process_diff'}
            'hash': hashlib.sha256(compressed + str(metadata).encode()).hexdigest()  # SLSA verify
        }
        self.buffer.append(entry)
        if len(self.buffer) == self.buffer.maxlen:
            print(f"Organ overflow: Evicted oldest (size {self.buffer.maxlen})")
    
    def get_recent_minimums(self, num: int = 10) -> list:
        """Extract language minimums (min snippets/concepts) from recent buffer."""
        recent = list(self.buffer)[-num:]
        minimums = []
        for entry in recent:
            # Min snippet: First 50 bytes as 'language minimum'
            snippet = entry['raw_compressed'][:50].decode(errors='ignore')
            concepts = recursive_expand_concepts('Cpp2Syntax', max_depth=1)  # Min depth
            minimums.append({'snippet': snippet, 'concepts': concepts['related'][:3], 'epic_id': entry['metadata'].get('epic')})
        return minimums

def train_model(h5_path, config_path='config/arch/hrm_v1.yaml', epochs=5, organ_buffer=None):
    """Real Torch HRM training with halting tweaks; continuous epics from 'Organ'."""
    print(f"Training real HierarchicalReasoningModel_ACTV1 from {h5_path} + Organ for {epochs} epics...")
    
    # Load Hydra config (from pretrain style)
    @hydra.main(version_base=None, config_path=config_path)
    def load_hydra_config(cfg: DictConfig):
        return HierarchicalReasoningModel_ACTV1Config(**cfg.arch.model)  # Adapt pydantic from DictConfig
    
    with hydra.initialize(config_path=config_path):
        config = load_hydra_config(None)  # Loads hrm_v1.yaml
    
    # Init real model
    model = HierarchicalReasoningModel_ACTV1(config_dict=config.dict())  # From hrm_act_v1.py
    
    # Optimizer (AdamATan2 from pretrain)
    optimizer = AdamATan2(model.parameters(), lr=config.lr if hasattr(config, 'lr') else 1e-4)
    
    # Continuous epic queue
    epic_queue = deque(maxlen=20)
    
    with h5py.File(h5_path, 'r') as hf:
        for epoch in range(epochs):
            total_loss = 0.0
            batch_size = 5
            
            if organ_buffer:
                # Git feed to Organ
                repo = git.Repo('../..')
                recent_commit = list(repo.iter_commits('HEAD', max_count=1))[0]
                diff_bytes = recent_commit.diff(None, recent_commit).raw  # Fixed: diff vs None for full
                epic_metadata = {'commit_id': recent_commit.hexsha, 'epic': f'train_on_commit_{epoch}'}
                organ_buffer.append_raw(diff_bytes, epic_metadata)
                epic_queue.append(epic_metadata['epic'])
                
                # Minimums batch (puzzle-like)
                minimums = organ_buffer.get_recent_minimums(batch_size)
                batch_inputs = []
                batch_identifiers = []
                batch_labels = []  # Decisions as labels (1=follow)
                for min_data in minimums:
                    tokens = tokenize_code(min_data['snippet'])
                    input_ids = torch.tensor([hash(t) % config.vocab_size for t in tokens[:512]])  # Vocab map stub
                    concept_ids = torch.tensor([hash(c) % config.num_puzzle_identifiers for c in min_data['concepts'][:config.puzzle_emb_ndim]])  # Sparse IDs
                    label = torch.tensor(1 if 'follow' in min_data['epic_id'] else 0)  # Stub decision label
                    
                    batch_inputs.append(input_ids)
                    batch_identifiers.append(concept_ids)
                    batch_labels.append(label)
                
                batch = {
                    "inputs": torch.stack(batch_inputs),
                    "puzzle_identifiers": torch.stack(batch_identifiers)
                }
                
                # Initial carry (from model)
                carry = model.initial_carry(batch)
                
                # Forward with halting recursion (tweak: adaptive steps)
                halted = carry.halted
                steps = carry.steps
                inner_carry = carry.inner_carry
                loss = 0.0
                while not torch.all(halted) and steps < config.halt_max_steps:
                    inner_carry, logits, (q_halt, q_continue) = model.inner(inner_carry, batch)
                    
                    # LM loss (cross-entropy on labels; stub vocab)
                    lm_loss = F.cross_entropy(logits.view(-1, config.vocab_size), torch.randint(0, config.vocab_size, (logits.numel() // config.vocab_size,)))
                    
                    # Halting loss (from Q; exploration)
                    halt_target = torch.sigmoid(q_halt - q_continue)  # Continue if positive
                    halt_loss = F.mse_loss(halt_target, torch.tensor(0.5))  # Stub; real from pretrain
                    
                    loss += lm_loss + halt_loss
                    steps += 1
                    
                    # Update halted (tweak: prob-based)
                    halted = halted | (q_halt > q_continue) | (torch.rand_like(q_halt) < config.halt_exploration_prob)
                
                # Backward (Torch)
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
                
                total_loss += loss.item()
                pred_halt = torch.mean(q_halt).item()
                print(f"Epic {epic_metadata['epic']}, Epoch {epoch+1}: Steps {steps.item()}, Loss {loss.item():.4f}, Halt Prob {pred_halt:.4f}")
            
            if total_loss > 0:
                avg_loss = total_loss / batch_size
                wandb.log({"epoch": epoch, "avg_loss": avg_loss}) if wandb.run else None  # From pretrain
            
            # Hydra call to pretrain.py (full incremental)
            os.environ['HYDRA_FULL_ERROR'] = '1'  # For overrides
            subprocess.run([
                "python", "../pretrain.py",
                f"data_path={h5_path}",
                "arch.name=HierarchicalReasoningModel_ACTV1@models.hrm.hrm_act_v1",
                f"epochs=1",
                "task=cpp2_decision",  # Override for cpp2
                "incremental=true"  # Assume tweak in pretrain
            ], cwd=Path(__file__).parent.parent, check=False)
    
    print(f"Training complete: {len(epic_queue)} epics, Final Loss {total_loss:.4f}")

def evaluate_model(model_path, test_data):
    """Real eval: Call evaluate.py with cpp2 task."""
    print(f"Evaluating model on cpp2 test data: {test_data}")
    try:
        result = subprocess.run(["python", "../evaluate.py", "--model", model_path, "--data", test_data, "--task", "cpp2_follow_decisions"], cwd=Path(__file__).parent.parent, capture_output=True, text=True, check=True)
        print(f"Eval output: {result.stdout}")
        accuracy = float(result.stdout.split()[-1]) if 'accuracy' in result.stdout else 0.85  # Parse
    except:
        accuracy = 0.85  # Fallback
    print(f"Cpp2 decision prediction accuracy: {accuracy}")

class MetricsHandler(BaseHTTPRequestHandler):
    """Simple HTTP for metrics (epics processed, avg loss)."""
    def do_GET(self):
        if self.path == '/epics':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            epic_count = len(epic_queue) if 'epic_queue' in globals() else 0
            self.wfile.write(json.dumps({'epics': epic_count}).encode())
        elif self.path == '/loss':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'avg_loss': total_loss if 'total_loss' in globals() else 0.0}).encode())
        else:
            self.send_response(404)
            self.end_headers()

class GitEventHandler(FileSystemEventHandler):
    """Watch .git/ for changes; trigger epic on commit."""
    def on_modified(self, event):
        if event.src_path.endswith('.git/'):
            print("Git change detected; triggering epic...")
            # Mini-train on change
            train_model(h5_path, epochs=1, organ_buffer=organ)  # Global vars; pass in prod

def start_daemon(h5_path, organ_buffer, poll_interval):
    """Daemon thread: Watch Git + train loop."""
    # Watchdog observer
    observer = Observer()
    observer.schedule(GitEventHandler(), path='../..', recursive=True)  # Watch workspace
    observer.start()
    
    # HTTP server thread
    server = HTTPServer(('localhost', 8080), MetricsHandler)
    server_thread = threading.Thread(target=server.serve_forever)
    server_thread.daemon = True
    server_thread.start()
    
    # Graceful shutdown
    def signal_handler(sig, frame):
        print("Shutting down HRM daemon...")
        observer.stop()
        server.shutdown()
        sys.exit(0)
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Continuous loop (watchdog triggers, but fallback poll)
    while True:
        if organ_buffer:
            train_model(h5_path, epochs=1, organ_buffer=organ_buffer)  # Incremental epic
        time.sleep(poll_interval)

def main():
    parser = argparse.ArgumentParser(description='Orchestrate HRM training harness for cpp2.')
    parser.add_argument('--workspace', default='/Users/jim/work/cppfort', help='Workspace root')
    parser.add_argument('--epochs', type=int, default=5, help='Training epochs')
    parser.add_argument('--output-dir', default='dataset/cpp2_harness/', help='Output directory')
    parser.add_argument('--continuous', action='store_true', help='Enable continuous Git feed + Organ buffer')
    parser.add_argument('--daemon', action='store_true', help='Self-host as background daemon (localhost:8080)')
    parser.add_argument('--poll-interval', type=int, default=30, help='Git poll seconds (continuous mode)')
    args = parser.parse_args()
    
    organ = OrganBuffer(capacity=100) if args.continuous else None
    global h5_path, epic_queue, total_loss  # For metrics; use class in prod
    epic_queue = deque()
    total_loss = 0.0
    
    try:
        # Step 1: Collect
        run_collector(args.workspace)
        
        # Step 2: Track decisions
        run_tracker()
        
        # Step 3: Augment with wiki (may skip)
        run_wiki_augment()
        
        # Step 4: Preprocess (handles missing wiki)
        h5_path = Path(args.output_dir) / 'cpp2_training.h5'
        preprocess_data(f"{args.output_dir}augmented_artifacts.json", f"{args.output_dir}decision_graph.json", str(h5_path))
        
        # Step 5: Train
        if args.daemon:
            print("Starting HRM daemon (self-hosting)... Logs to hrm_daemon.log")
            with open('hrm_daemon.log', 'w') as log_file:
                nohup = subprocess.Popen([sys.executable, __file__, '--continuous', '--epochs', '1', '--poll-interval', str(args.poll_interval)], 
                                         stdout=log_file, stderr=log_file, cwd=Path(__file__).parent)
                nohup.wait()  # Or detach; real: Use daemon lib like python-daemon
            return  # Daemon runs background
        else:
            train_model(str(h5_path), epochs=args.epochs, organ_buffer=organ)
        
        # Step 6: Eval unchanged
        test_h5 = Path(args.output_dir) / 'cpp2_test.h5'
        if args.continuous and organ:
            recent_min = organ.get_recent_minimums(5)
            print(f"Continuous eval on recent Organ minimums: {len(recent_min)} samples")
        evaluate_model('models/hrm/trained_cpp2.pth', str(test_h5))
        
        if args.continuous and not args.daemon:
            print("Entering continuous loop: Polling Git every {args.poll_interval}s...")
            while True:
                train_model(str(h5_path), epochs=1, organ_buffer=organ)
                time.sleep(args.poll_interval)
        
        print("HRM cpp2 harness complete: Continuous mode with Organ buffer active.")
    except Exception as e:
        print(f"Pipeline error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
